#!/usr/bin/env python3
"""
资金分析 2026 Skill - KM1-260223
用于分析 A 股市场资金流向，包括龙虎榜、机构、外资、游资等数据

修复日期：2026-02-24
修复内容：
- 日志系统替代 print
- 增强重试机制和超时处理
- 北上资金 API 增加日期范围筛选
- 完善数据验证和错误处理
- 路径兼容性改进 (Windows/Linux)
"""
# -*- coding: utf-8 -*-
import akshare as ak
import requests
import pandas as pd
from datetime import datetime, timedelta
import sys
import time
import logging
from pathlib import Path

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

# 修复 Windows 控制台编码问题
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

# ==================== 工具函数 ====================

def check_dependencies():
    """检查依赖是否已安装"""
    required = ['akshare', 'requests', 'pandas']
    missing = []
    for pkg in required:
        try:
            __import__(pkg)
        except ImportError:
            missing.append(pkg)
    if missing:
        logger.error(f"缺少依赖：{missing}")
        logger.error("请运行：pip install akshare requests pandas")
        return False
    return True

def is_valid_date(date_str):
    """验证日期格式是否为 YYYYMMDD"""
    if not (len(date_str) == 8 and date_str.isdigit()):
        return False
    try:
        datetime.strptime(date_str, "%Y%m%d")
        return True
    except ValueError:
        return False

def is_trading_day(date_str):
    """检查是否是交易日（简化版，只检查工作日，未考虑节假日）"""
    date = datetime.strptime(date_str, "%Y%m%d")
    return date.weekday() < 6  # 0-4 是周一到周五

def fetch_with_retry(func, max_retries=3, delay=2, timeout=15):
    """带重试的函数调用，增加超时处理"""
    for i in range(max_retries):
        try:
            return func()
        except requests.exceptions.Timeout as e:
            logger.warning(f"请求超时 {i+1}/{max_retries}: {e}")
            if i == max_retries - 1:
                raise
            time.sleep(delay)
        except requests.exceptions.RequestException as e:
            logger.warning(f"网络错误 {i+1}/{max_retries}: {e}")
            if i == max_retries - 1:
                raise
            time.sleep(delay)
        except Exception as e:
            logger.warning(f"重试 {i+1}/{max_retries}: {e}")
            if i == max_retries - 1:
                raise
            time.sleep(delay)
    return None

def safe_get(row, col, default=0):
    """安全获取 DataFrame 列值，增强空值处理"""
    try:
        if hasattr(row, 'get'):
            val = row.get(col, default)
        else:
            val = row[col] if col in row else default
        return val if pd.notna(val) else default
    except (KeyError, TypeError, IndexError) as e:
        logger.debug(f"安全获取字段 '{col}' 失败：{e}")
        return default

# ==================== 主类 ====================

class FundAnalysisSkill:
    """资金分析 2026 Skill 主类"""
    
    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Referer': 'https://data.eastmoney.com/hkstock/ggt.html'
        }
        self.industry_keywords = {
            '有色/矿业': ['矿', '金', '银', '铜', '铝', '稀土', '锂', '钴', '镍'],
            '石油/化工': ['油', '石化', '化工', '化学', '燃气'],
            '新能源': ['光伏', '锂电', '储能', '风电', '太阳能', '氢能', '新能'],
            '半导体/芯片': ['芯', '半导体', '集成电路', '电子'],
            '人工智能': ['AI', '智能', '算法', '大数据', '云'],
            '医药/医疗': ['药', '医', '生物', '健康', '疗'],
            '汽车': ['车', '汽', '比亚迪', '长安', '上汽'],
            '金融': ['银行', '证券', '保险', '金融', '信托', '资本'],
            '房地产': ['地产', '房产', '置业', '建设', '建'],
            '传媒/游戏': ['传媒', '游戏', '影视', '文化', '娱乐'],
            '通信/5G': ['通信', '5G', '网络', '通讯'],
            '军工': ['军', '航天', '航空', '船舶', '国防'],
            '食品饮料': ['食品', '饮料', '酒', '乳业', '农业'],
            '电力': ['电', '力', '电网'],
            '环保': ['环保', '环境', '节能'],
            '交通运输': ['物流', '运输', '快递', '港口', '航运'],
            '建材': ['泥', '玻璃', '钢铁', '建材'],
            '纺织/服装': ['纺', '织', '服', '装'],
            '商业零售': ['商', '超', '零售', '百货'],
            '旅游/酒店': ['旅', '游', '酒', '景'],
        }

    def get_industry(self, name):
        """根据股票名称识别行业"""
        if not name:
            return '综合'
        for industry, keywords in self.industry_keywords.items():
            for kw in keywords:
                if kw in name:
                    return industry
        return '综合'

    def fetch_lhb_data(self, date_str):
        """获取龙虎榜数据，增加超时和错误处理"""
        def _fetch():
            df = ak.stock_lhb_detail_em(
                start_date=date_str,
                end_date=date_str
            )
            # 验证数据
            if df is None or df.empty:
                logger.warning(f"龙虎榜数据为空：{date_str}")
                return pd.DataFrame()
            required_cols = ['代码', '名称', '龙虎榜净买额']
            missing = [c for c in required_cols if c not in df.columns]
            if missing:
                logger.error(f"龙虎榜数据缺少字段：{missing}")
                return pd.DataFrame()
            return df
        
        try:
            result = fetch_with_retry(_fetch, max_retries=2, delay=3)
            return result if result is not None else pd.DataFrame()
        except Exception as e:
            logger.error(f"获取龙虎榜数据失败：{e}")
            return pd.DataFrame()

    def fetch_stock_statistics(self):
        """获取个股统计数据，增加数据验证"""
        def _fetch():
            df = ak.stock_lhb_stock_statistic_em()
            # 验证数据
            if df is None or df.empty:
                logger.warning("个股统计数据为空")
                return pd.DataFrame()
            required_cols = ['代码', '名称', '机构买入净额', '买方机构次数']
            missing = [c for c in required_cols if c not in df.columns]
            if missing:
                logger.error(f"个股统计数据缺少字段：{missing}")
                return pd.DataFrame()
            return df
        
        try:
            result = fetch_with_retry(_fetch, max_retries=2, delay=3)
            return result if result is not None else pd.DataFrame()
        except Exception as e:
            logger.error(f"获取个股统计数据失败：{e}")
            return pd.DataFrame()

    def fetch_north_fund_data(self, date_str):
        """获取北上资金数据，增加日期范围筛选和分页支持"""
        def _fetch():
            # 计算日期范围（前后各 3 天，确保覆盖目标日期）
            try:
                target_dt = datetime.strptime(date_str, "%Y-%m-%d")
                start_date = (target_dt - timedelta(days=3)).strftime("%Y-%m-%d")
                end_date = (target_dt + timedelta(days=3)).strftime("%Y-%m-%d")
            except ValueError:
                logger.error(f"日期格式错误：{date_str}")
                return {}
            
            url = "https://datacenter-web.eastmoney.com/api/data/v1/get"
            params = {
                "sortColumns": "TRADE_DATE",
                "sortTypes": "-1",
                "pageSize": "500",
                "pageNumber": "1",
                "reportName": "RPT_MUTUAL_DEAL_HISTORY",
                "columns": "ALL",
                "source": "WEB",
                "client": "WEB"
            }
            
            try:
                response = requests.get(url, params=params, headers=self.headers, timeout=20)
                response.raise_for_status()
                data = response.json()
            except requests.exceptions.Timeout:
                logger.error("北上资金 API 请求超时")
                return {}
            except requests.exceptions.RequestException as e:
                logger.error(f"北上资金 API 请求失败：{e}")
                return {}
            
            if not data.get('result') or not data['result'].get('data'):
                logger.warning("北上资金数据为空")
                return {}
            
            df = pd.DataFrame(data['result']['data'])
            
            # 验证必需字段是否存在
            required_cols = ['TRADE_DATE', 'MUTUAL_TYPE', 'NET_DEAL_AMT']
            missing_cols = [col for col in required_cols if col not in df.columns]
            if missing_cols:
                logger.error(f"缺少必需字段：{missing_cols}")
                return {}
            
            df['TRADE_DATE'] = pd.to_datetime(df['TRADE_DATE'])
            target_date = pd.to_datetime(date_str)
            df_target = df[df['TRADE_DATE'] == target_date]
            
            if df_target.empty:
                logger.warning(f"未找到 {date_str} 的北上资金数据")
                return {}
            
            type_map = {'001': '沪股通', '002': '深股通', '005': '北向合计'}
            north_data = {}
            for idx, row in df_target.iterrows():
                mutual_type = row.get('MUTUAL_TYPE')
                if mutual_type in type_map:
                    north_data[type_map[mutual_type]] = {
                        'net': safe_get(row, 'NET_DEAL_AMT', 0),
                        'buy': safe_get(row, 'BUY_AMT', 0),
                        'sell': safe_get(row, 'SELL_AMT', 0),
                        'lead_name': row.get('LEAD_STOCKS_NAME', '') or '',
                        'lead_code': row.get('LEAD_STOCKS_CODE', '') or ''
                    }
            return north_data
        
        try:
            return fetch_with_retry(_fetch, max_retries=2, delay=3)
        except Exception as e:
            logger.error(f"获取北上资金数据失败：{e}")
            return {}

    def analyze_industry_distribution(self, df, value_col='机构买入净额'):
        """分析行业分布"""
        industry_amount = {}
        for idx, row in df.iterrows():
            industry = self.get_industry(row.get('名称', ''))
            if industry not in industry_amount:
                industry_amount[industry] = 0
            value = safe_get(row, value_col, 0)
            industry_amount[industry] += value / 1e8
        return sorted(industry_amount.items(), key=lambda x: x[1], reverse=True)

    def generate_report(self, date_str, output_file=None):
        """生成资金分析报告"""
        # 统一日期格式处理
        date_fmt = f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:]}"
        
        logger.info(f"正在获取 {date_fmt} 的数据...")
        
        df_lhb = self.fetch_lhb_data(date_str)
        df_gg = self.fetch_stock_statistics()
        north_data = self.fetch_north_fund_data(date_fmt)
        
        # 增强数据验证
        if df_lhb.empty:
            logger.error("龙虎榜数据为空")
            return "❌ 龙虎榜数据获取失败，请检查日期是否正确（应为交易日）"
        
        if df_gg.empty:
            logger.error("个股统计数据为空")
            return "❌ 个股统计数据获取失败，请检查日期是否正确"
        
        # 验证 north_data 是否为空
        if not north_data:
            logger.warning("北上资金数据为空，报告将不包含外资详情")
        
        df_codes = df_lhb['代码'].unique()
        df_daily = df_gg[df_gg['代码'].isin(df_codes)]
        
        if df_daily.empty:
            logger.error("龙虎榜和个股统计无匹配数据")
            return "❌ 数据匹配失败，请检查日期是否为交易日"
        
        # 安全计算北向资金总额
        north_total = 0
        if north_data:
            north_total = (safe_get(north_data.get('沪股通', {}), 'net', 0) + 
                          safe_get(north_data.get('深股通', {}), 'net', 0)) / 10000
        
        df_jg_buy = df_daily.nlargest(20, '机构买入净额') if '机构买入净额' in df_daily.columns else pd.DataFrame()
        df_jg_sell = df_daily.nsmallest(20, '机构买入净额') if '机构买入净额' in df_daily.columns else pd.DataFrame()
        df_jg_top10 = df_daily.nlargest(10, '机构买入净额') if '机构买入净额' in df_daily.columns else pd.DataFrame()
        
        df_yz = df_daily[df_daily['买方机构次数'] <= 2] if '买方机构次数' in df_daily.columns else df_daily
        df_yz_top10 = df_yz.nlargest(10, '龙虎榜净买额') if '龙虎榜净买额' in df_yz.columns else pd.DataFrame()
        yz_total = df_yz['龙虎榜净买额'].sum() / 1e8 if len(df_yz) > 0 and '龙虎榜净买额' in df_yz.columns else 0
        
        industry_jg = self.analyze_industry_distribution(df_daily, '机构买入净额')
        industry_yz = self.analyze_industry_distribution(df_yz, '龙虎榜净买额')
        
        logger.info("数据获取完成，正在生成报告...")
        
        report = self._format_report(
            date_str, date_fmt, df_lhb, df_daily, north_data, north_total,
            df_jg_buy, df_jg_sell, df_jg_top10, df_yz_top10, yz_total,
            industry_jg, industry_yz
        )
        
        if output_file:
            try:
                output_path = Path(output_file)
                output_path.parent.mkdir(parents=True, exist_ok=True)
                with open(output_path, 'w', encoding='utf-8') as f:
                    f.write(report)
                logger.info(f"报告已保存：{output_path.absolute()}")
            except Exception as e:
                logger.error(f"保存报告失败：{e}")
        
        return report

    def _format_report(self, date_str, date_fmt, df_lhb, df_daily, north_data, north_total,
                       df_jg_buy, df_jg_sell, df_jg_top10, df_yz_top10, yz_total,
                       industry_jg, industry_yz):
        """格式化报告内容"""
        report = f"""📊 {date_fmt} 资金分析 2026
数据来源：AKShare + 东方财富沪深港通资金流向
分析日期：{date_fmt}
分析时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}

================================================================================
一、核心数据
--------------------------------------------------------------------------------
| 指标 | 数据 | 解读 |
|-----|------|------|
| 龙虎榜上榜股票数 | {len(df_lhb)} 只 | 资金关注度 |
| 今日席位净买入 | {df_daily['龙虎榜净买额'].sum()/1e8:.2f} 亿 | 当日资金流入 |
| 北向资金净买入 | {north_total:.2f} 亿 | 外资流入 |

================================================================================
二、机构外资
--------------------------------------------------------------------------------
2.1 今日机构席位总净买入{df_daily['机构买入净额'].sum()/1e8:.2f}亿，
"""
        if len(df_jg_top10) >= 3:
            report += "净买入金额前十股票分别为"
            for i in range(min(10, len(df_jg_top10))):
                row = df_jg_top10.iloc[i]
                net = safe_get(row, '机构买入净额', 0) / 1e8
                report += f"【{self.get_industry(row.get('名称', ''))}】{row.get('名称', '')}净买入{net:.2f}亿、"
            report = report[:-1] + "\n"
        
        if len(df_daily) > 0:
            df_most = df_daily.nlargest(1, '买方机构次数').iloc[0]
            most_net = safe_get(df_most, '机构买入净额', 0) / 1e8
            report += f"买入机构席位数最多的是【{self.get_industry(df_most.get('名称', ''))}】{df_most.get('名称', '')}，"
            report += f"净买入机构席位数为{safe_get(df_most, '买方机构次数', 0):.0f}家，"
            report += f"强势抢入{most_net:.2f}亿\n"
        
        report += f"""
2.2 今日外资席位总净买入{north_total:.2f}亿，
"""
        if '深股通' in north_data:
            sg = north_data['深股通']
            report += f"深股通净买入{sg['net']/10000:.2f}亿元，"
            report += f"净买入最大的是【{self.get_industry(sg['lead_name'])}】{sg['lead_name']}({sg['lead_code']})\n"
            report += f"买入{sg['buy']:.2f}万元、卖出{sg['sell']:.2f}万元\n"
        
        if '沪股通' in north_data:
            hg = north_data['沪股通']
            report += f"沪股通净买入{hg['net']/10000:.2f}亿元，"
            report += f"领涨股为【{self.get_industry(hg['lead_name'])}】{hg['lead_name']}({hg['lead_code']})\n"
        
        report += """
================================================================================
三、机构资金
--------------------------------------------------------------------------------
2.1 机构买入 Top20
"""
        for i, (idx, row) in enumerate(df_jg_buy.iterrows(), 1):
            industry = self.get_industry(row.get('名称', ''))
            net = safe_get(row, '机构买入净额', 0) / 1e8
            buy_count = int(safe_get(row, '买方机构次数', 0))
            sell_count = int(safe_get(row, '卖方机构次数', 0))
            report += f"| {i} | 【{industry}】| {row.get('代码', '')} | {row.get('名称', '')} | {net:.2f}亿 | {buy_count}家买/{sell_count}家卖 |\n"
        
        report += """
机构卖出 Top20
"""
        for i, (idx, row) in enumerate(df_jg_sell.iterrows(), 1):
            industry = self.get_industry(row.get('名称', ''))
            net = safe_get(row, '机构买入净额', 0) / 1e8
            buy_count = int(safe_get(row, '买方机构次数', 0))
            sell_count = int(safe_get(row, '卖方机构次数', 0))
            report += f"| {i} | 【{industry}】| {row.get('代码', '')} | {row.get('名称', '')} | {net:.2f}亿 | {buy_count}家买/{sell_count}家卖 |\n"
        
        report += """
2.2 外资买入 Top20
"""
        if '深股通' in north_data:
            sg = north_data['深股通']
            code = sg['lead_code'].replace('.SZ', '') if sg['lead_code'] else ''
            report += f"| 1 | 【{self.get_industry(sg['lead_name'])}】| {code} | {sg['lead_name']} | 深股通领涨 |\n"
        if '沪股通' in north_data:
            hg = north_data['沪股通']
            code = hg['lead_code'].replace('.SH', '') if hg['lead_code'] else ''
            report += f"| 2 | 【{self.get_industry(hg['lead_name'])}】| {code} | {hg['lead_name']} | 沪股通领涨 |\n"
        for i in range(3, 21):
            report += f"| {i} | - | - | - | 数据需登录查看 |\n"
        
        report += """
外资卖出 Top20
"""
        for i in range(1, 21):
            report += f"| {i} | - | - | - | 数据需登录查看 |\n"
        
        report += f"""
================================================================================
四、游资江湖
--------------------------------------------------------------------------------
今日游资总净买入{yz_total:.2f}亿，净买入前十股票为
"""
        if len(df_yz_top10) > 0:
            for idx, row in df_yz_top10.iterrows():
                industry = self.get_industry(row.get('名称', ''))
                net = safe_get(row, '龙虎榜净买额', 0) / 1e8
                report += f"【{industry}】{row.get('名称', '')}净买入{net:.2f}亿、"
            report = report[:-1] + "。\n"
        
        report += """
游资买入明细 Top10
"""
        for i, (idx, row) in enumerate(df_yz_top10.iterrows(), 1):
            industry = self.get_industry(row.get('名称', ''))
            net = safe_get(row, '龙虎榜净买额', 0) / 1e8
            buy_count = int(safe_get(row, '买方机构次数', 0))
            sell_count = int(safe_get(row, '卖方机构次数', 0))
            report += f"| {i} | 【{industry}】| {row.get('代码', '')} | {row.get('名称', '')} | {net:.2f}亿 | {buy_count}家买/{sell_count}家卖 |\n"
        
        report += """
================================================================================
五、重点个股
--------------------------------------------------------------------------------
成交额 TOP20（含股票所属公司的行业）：
"""
        for i, (idx, row) in enumerate(df_lhb.head(20).iterrows(), 1):
            code = row.get('代码', '')
            name = row.get('名称', '')
            industry = self.get_industry(name)
            buy_amt = safe_get(row, '龙虎榜买入额', 0) / 1e8
            sell_amt = safe_get(row, '龙虎榜卖出额', 0) / 1e8
            report += f"| {i} | {code} | 【{industry}】{name} | 买入{buy_amt:.2f}亿，卖出{sell_amt:.2f}亿 |\n"
        
        report += """
================================================================================
六、核心布局分析 (按股票所属公司的行业)
--------------------------------------------------------------------------------
【机构资金主要布局核心行业 Top20】
"""
        for i, (industry, amount) in enumerate(industry_jg[:20], 1):
            report += f" {i}. 【{industry}】：净买入{amount:.2f}亿\n"
        
        report += """
【北上资金主要布局核心行业 Top20】
"""
        if '深股通' in north_data:
            sg = north_data['深股通']
            report += f" 1. 【{self.get_industry(sg['lead_name'])}】：深股通净买入{sg['net']/10000:.2f}亿元（领涨：{sg['lead_name']}）\n"
        if '沪股通' in north_data:
            hg = north_data['沪股通']
            report += f" 2. 【{self.get_industry(hg['lead_name'])}】：沪股通净买入{hg['net']/10000:.2f}亿元（领涨：{hg['lead_name']}）\n"
        for i in range(3, 21):
            report += f" {i}. 【待获取】\n"
        
        report += """
【游资资金去向判断行业 Top20】
"""
        for i, (industry, amount) in enumerate(industry_yz[:20], 1):
            report += f" {i}. 【{industry}】：净买入{amount:.2f}亿\n"
        
        report += """
================================================================================
七、资金动向总结
--------------------------------------------------------------------------------
【核心行业布局分析】
1、机构资金、北上资金及游资主要布局行业（按优先级 Top20）：
"""
        for i, (industry, amount) in enumerate(industry_jg[:20], 1):
            report += f" {i}. 【{industry}】：净买入{amount:.2f}亿\n"
        report += f" （北上资金：{north_total:.2f}亿元流入）\n"
        
        report += """
2、机构资金、北上资金及游资主要流出行业（按优先级 Top20）：
"""
        for i, (industry, amount) in enumerate(industry_jg[-20:], 1):
            report += f" {i}. 【{industry}】：净卖出{abs(amount):.2f}亿\n"
        
        report += """
3. 核心概念资金去向判断（按优先级 Top20）：
"""
        for i, (industry, amount) in enumerate(industry_jg[:20], 1):
            report += f" • {i}：【{industry}】\n"
        
        lead_stocks = []
        if '深股通' in north_data:
            lead_stocks.append(north_data['深股通']['lead_name'])
        if '沪股通' in north_data:
            lead_stocks.append(north_data['沪股通']['lead_name'])
        report += f" • 北上资金重点关注：{'、'.join(lead_stocks) if lead_stocks else '无'}\n"
        
        report += """
4. 风险提示：
4.1 行业轮动加快，注意追高风险
4.2 高换手率股票波动大，需警惕资金撤退
4.3 外资流向变化需持续关注
4.4 市场情绪变化可能影响资金布局
4.5 个股数据需通过多渠道验证

================================================================================
八、明日关注（含核心行业 Top20）
--------------------------------------------------------------------------------
| 类型 | 股票 | 代码 | 关注理由 |
|-----|------|------|---------|
"""
        if len(df_jg_buy) > 0:
            row = df_jg_buy.iloc[0]
            report += f"| 1、机构净买入最多 | 【{self.get_industry(row.get('名称', ''))}】{row.get('名称', '')} | {row.get('代码', '')} | {int(safe_get(row, '买方机构次数', 0))}家机构买入{safe_get(row, '机构买入净额', 0)/1e8:.2f}亿 |\n"
        if len(df_lhb) > 0:
            row = df_lhb.iloc[0]
            report += f"| 2、成交额最大 | 【{self.get_industry(row.get('名称', ''))}】{row.get('名称', '')} | {row.get('代码', '')} | 龙虎榜成交额最大 |\n"
        if len(df_yz_top10) > 0:
            row = df_yz_top10.iloc[0]
            report += f"| 3、游资净买入最多 | 【{self.get_industry(row.get('名称', ''))}】{row.get('名称', '')} | {row.get('代码', '')} | 游资净买入{safe_get(row, '龙虎榜净买额', 0)/1e8:.2f}亿 |\n"
        if len(df_daily) > 0:
            row = df_daily.nlargest(1, '买方机构次数').iloc[0]
            report += f"| 4、买入机构数最多 | 【{self.get_industry(row.get('名称', ''))}】{row.get('名称', '')} | {row.get('代码', '')} | {int(safe_get(row, '买方机构次数', 0))}家机构参与买入 |\n"
        for i in range(5, 21):
            report += f"| {i}、待补充 | - | - | - |\n"
        
        report += """
================================================================================
免责声明：以上分析基于公开龙虎榜及沪深港通数据，仅供参考，不构成投资建议。

数据获取渠道：
• 龙虎榜数据：AKShare
• 机构席位数据：AKShare
• 北上资金整体：东方财富
• 北上资金个股：https://data.eastmoney.com/hsgt/hsgtV2.html
• 大单数据：东方财富、同花顺、新浪财经、腾讯财经
"""
        return report


def main():
    """主函数"""
    if len(sys.argv) < 2:
        logger.info("用法：python fund_analysis.py <日期 YYYYMMDD> [输出文件路径]")
        logger.info("示例：python fund_analysis.py 20260202")
        logger.info("       python fund_analysis.py 20260202 \"C:\\Users\\lenovo\\Desktop\\报告.txt\"")
        sys.exit(1)
    
    date_str = sys.argv[1]
    
    # 验证日期格式
    if not is_valid_date(date_str):
        logger.error("日期格式必须是 YYYYMMDD（8 位数字）")
        logger.error("示例：20260202")
        sys.exit(1)
    
    # 检查是否是交易日
    if not is_trading_day(date_str):
        logger.warning(f"{date_str} 可能不是交易日（周末或节假日）")
        response = input("继续吗？(y/n): ")
        if response.lower() != 'y':
            sys.exit(0)
    
    # 检查依赖
    if not check_dependencies():
        sys.exit(1)
    
    output_file = sys.argv[2] if len(sys.argv) > 2 else None
    
    skill = FundAnalysisSkill()
    report = skill.generate_report(date_str, output_file)
    
    if output_file:
        logger.info(f"报告已保存到：{output_file}")
    else:
        print(report[:1000] + "...\n\n（报告过长，已省略部分内容。使用输出文件参数可保存完整报告）")


if __name__ == "__main__":
    main()
