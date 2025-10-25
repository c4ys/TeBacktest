# TeBacktest - AI 编码代理指令

## 项目概述

TeBacktest 是一个轻量级的加密货币回测框架，适用于 BTCUSDT，使用 Python 3.11、pandas、talipp 技术指标库和币安视觉（Binance Vision）历史数据。该框架通过逐根 K 线增量执行的方式，实现快速的策略开发和性能分析。

## 架构

### 核心组件

1.  **DataLoader** (`backtest/data_loader.py`)
    *   下载币安视觉每月的 BTCUSDT-30m K 线数据。
    *   智能跳过已下载/合并的 CSV 文件（通过检查 `.csv` 文件是否存在，而非 `.zip` 文件）。
    *   提供 `merge_data()` 方法，将 37 个月度文件合并为单个标准化文件，并确保时间戳处理一致。
    *   支持通过 `load_data()` 加载合并后的文件或单个月度文件。
    *   **关键模式**：通过 `_normalize_timestamp()` 方法处理毫秒和微秒两种格式的时间戳。

2.  **Strategy 基类** (`backtest/strategy.py`)
    *   一个抽象基类，要求实现两个方法：`init(data)` 和 `next(index, row)`。
    *   `init()` 在回测开始时调用一次（用于设置指标，**禁止**预先填充数据）。
    *   `next()` 为每根 K 线返回一个 `Order` 对象或 `None`（接收当前 K 线的 OHLCV 数据，格式为 pandas Series）。
    *   talipp 库的指标在 `next()` 方法中**增量**更新，而不是一次性全部计算。
    *   示例：`EMACrossoverStrategy` (`strategies/ma_crossover.py`) 展示了如何增量更新 EMA。

3.  **BacktestEngine** (`backtest/engine.py`)
    *   根据 OHLCV 数据逐根 K 线执行策略。
    *   维护持仓状态和资金权益曲线。
    *   目前仅支持：市价单（MARKET orders）、仅多头持仓。
    *   计算持仓的未实现盈亏。
    *   在回测结束时平掉所有未平仓头寸。

4.  **Order 系统** (`backtest/order.py`)
    *   工厂方法：`Order.market_buy()`、`Order.market_sell()`、`Order.limit_buy()`、`Order.limit_sell()`。
    *   `size` 参数是投入资金的比例（0.0 到 1.0），而不是绝对数量。
    *   `__post_init__` 方法中的验证逻辑会强制检查 `size` 的边界和必需参数。

5.  **PerformanceMetrics** (`backtest/metrics.py`)
    *   计算指标：总回报率、胜率、盈利因子、最大回撤、夏普比率（基于 30 分钟 K 线进行年化）。
    *   夏普比率的计算假设每年有 48 根 K 线/天 × 365 天 = 17,520 个周期。

### 数据流

```
download_data.py
  → DataLoader.download_binance_klines() [如果 .csv 文件已存在则跳过]
  → DataLoader.merge_data() [创建 BTCUSDT-30m-merged.csv]

main.py
  → DataLoader.load_data() [优先加载合并文件]
  → get_strategy_class_from_file() [动态导入策略类]
  → BacktestEngine.run(ohlcv_data)
    → Strategy.init() [一次性初始化]
    → 对每根 K 线: Strategy.next() → Order → Engine._execute_order()
  → PerformanceMetrics.calculate() [最终性能分析]
```

## 关键模式与约定

### 增量指标更新

所有 talipp 指标必须在 `Strategy.next()` 中逐根 K 线进行更新。框架**不会**使用历史数据预填充指标。

```python
def next(self, index: int, row: pd.Series) -> Optional[Order]:
    close = float(row["close"])
    self.fast_ma.add(close)  # 一次只添加一个值
    fast_value = self.fast_ma[-1] if len(self.fast_ma) > 0 else None
    # ... 使用 fast_value 进行逻辑判断
```

### 订单大小的语义

订单大小（size）是资金的比例（0.0-1.0），**不是**绝对数量。引擎会将其乘以 `position_size` 参数（默认为 0.95）和当前资金。

```python
Order.market_buy(size=0.5)  # 使用 (当前资金 * position_size) 的 50%
```

### 交易执行模型

*   引擎目前只处理市价单（MARKET），限价单（LIMIT）/止损单（STOP）尚未实现。
*   同一时间只允许一个持仓（仅多头）。
*   开仓和平仓都会计算手续费。
*   尚不支持空头持仓。

### 数据加载优先级

`DataLoader.load_data()` 会自动优先加载合并后的文件（如果存在），否则将回退到加载单个月度文件。两种方式产生的输出完全相同。

## 开发工作流

### 运行回测

```bash
# 下载并合并数据（已下载的文件会被跳过）
uv run download_data.py

# 使用指定策略运行回测
uv run main.py strategies/ma_crossover.py
```

### 创建新策略

1.  在 `strategies/` 目录下创建一个新文件。
2.  继承 `Strategy` 基类。
3.  实现 `init()`（用于设置指标）和 `next()`（用于返回 `Order` 或 `None`）。
4.  使用 talipp 指标，并通过 `.add()` 方法进行增量更新。
5.  返回 `Order.market_buy()` / `Order.market_sell()` 或 `None`。

示例结构：
```python
from backtest.strategy import Strategy
from backtest.order import Order
from talipp.indicators import EMA

class MyStrategy(Strategy):
    def __init__(self):
        super().__init__(name="MyStrategy")
        self.ema = None

    def init(self, data):
        self.ema = EMA(20)  # 不要预填充数据

    def next(self, index, row):
        self.ema.add(float(row["close"]))
        if len(self.ema) < 2:
            return None
        # 生成信号...
        return Order.market_buy() if signal else None
```

### 数据注意事项

*   **OHLCV 列**：open, high, low, close, volume（使用 `loader.prepare_ohlcv(data)` 进行准备）。
*   **时间戳处理**：数据索引是 pandas 的 DateTime 类型，可通过 `for timestamp, row in data.iterrows()` 循环访问。
*   **数据范围**：默认回测范围是 2022-09-01 到 2025-08-31（可在 `main.py` 中覆盖）。
*   **时区**：所有时间戳均为 UTC（币安标准）。

## 关键文件参考

*   **入口点**：`main.py` - 协调数据加载 → 策略 → 引擎 → 指标计算。
*   **策略模板**：`strategies/ma_crossover.py` - 参考实现。
*   **回测循环**：`BacktestEngine.run()` - 理解增量执行模型。
*   **数据工具**：`DataLoader.load_data()` - 处理文件加载和时间戳标准化。

## 需要避免的常见陷阱

1.  **预填充指标**：不要在 `init()` 中对所有历史数据调用 `.add()`，应让引擎在 `next()` 中逐根 K 线调用。
2.  **忘记平仓**：虽然回测结束时会自动平仓，但应考虑在策略中加入明确的退出信号。
3.  **订单大小混淆**：`size` 是资金比例（0.0-1.0），不是数量。引擎会根据资金和价格计算实际数量。
4.  **类型转换**：行数据是 pandas Series，其 `dtype` 为 `object`，需要转换为浮点数：`float(row["close"])`。
5.  **手续费重复计算**：开仓和平仓都会计算手续费，策略设计时需考虑此成本。

## 性能预期

使用参考的 EMA(300,430) 策略：
*   在 2022-09 至 2025-08 期间（52,559 根 K 线）总回报率约为 209%。
*   总交易次数 37 次，胜率 32%。
*   夏普比率 1.32。
*   回测在 10 秒内完成。

---

*最后更新于：2025-10-25*
