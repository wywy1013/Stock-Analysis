# 📊 资金分析 2026 使用说明

## 快速开始

### 1️⃣ 安装依赖

打开命令行（PowerShell 或 CMD），运行：

```bash
pip install akshare requests pandas
```

### 2️⃣ 运行脚本

```bash
# 基本用法
python fund_analysis.py <日期 YYYYMMDD>

# 示例 - 分析 2026 年 2 月 21 日（周五）
python fund_analysis.py 20260221

# 保存到指定文件
python fund_analysis.py 20260221 "C:\Users\lenovo\Desktop\资金分析报告_20260221.txt"
```

---

## 📅 日期格式

- **必须是 8 位数字**：`YYYYMMDD`
- **必须是交易日**（周一至周五，节假日可能无数据）
- **示例**：
  - ✅ `20260221` - 正确
  - ❌ `2026-02-21` - 错误（有横杠）
  - ❌ `2026022` - 错误（少一位）

---

## 📋 报告内容

生成的报告包含：

1. **核心数据** - 龙虎榜、席位、北向资金概览
2. **机构外资** - 机构席位和外资流向分析
3. **机构资金** - 买入/卖出 Top20
4. **游资江湖** - 游资动向和明细
5. **重点个股** - 成交额 Top20
6. **核心布局** - 行业资金分布
7. **资金动向** - 总结和风险提示
8. **明日关注** - 重点关注股票

---

## 🔧 常见问题

### Q: 提示"缺少依赖"
**A:** 运行 `pip install akshare requests pandas` 安装依赖

### Q: 数据获取失败
**A:** 
- 检查日期是否是交易日
- 检查网络连接
- 可能是 API 临时故障，稍后再试

### Q: 报告保存路径错误
**A:** 使用完整路径，如：
```bash
python fund_analysis.py 20260221 "C:\Users\lenovo\Desktop\报告.txt"
```

### Q: 北上资金数据为空
**A:** 
- 可能是非交易日
- 东方财富 API 临时故障
- 报告仍会生成，只是不包含外资详情

---

## 📞 技术支持

- **数据来源**: AKShare + 东方财富
- **脚本位置**: `C:\Users\lenovo\Desktop\fund_analysis.py`
- **技能源码**: `C:\Users\lenovo\.openclaw\workspace\skills\fund-analysis-2026\`

---

## ⚠️ 免责声明

以上分析基于公开数据，仅供参考，**不构成投资建议**。
股市有风险，投资需谨慎！

---

**最后更新**: 2026-02-24
**版本**: KM1-260223 (修复版)
