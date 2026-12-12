# Factor Lab

单因子检验与回测看板。后端用 FastAPI 从 ClickHouse 读取日频行情和因子宽表，完成 IC、分组回测、衰减和自相关计算；前端用 Vue 3 + Canvas 绘制图表，支持单因子细看和多因子横向对比。

## 目录结构

```
.
├── app/
│   ├── api.py         FastAPI 接口与后台任务队列
│   ├── db.py          ClickHouse 查询与表结构发现
│   ├── market.py      后复权因子、涨停开盘过滤、未来收益
│   ├── ic.py          截面 Spearman IC、Newey-West t 检验、IC 衰减与自相关
│   ├── backtest.py    等频分组、多空收益、换手率
│   ├── metrics.py     年化收益、夏普、最大回撤
│   ├── pipeline.py    单因子检验串联与前端数据抽样
│   ├── factors.py     因子频率与宽表路由
│   └── settings.py    连接参数与回测口径
├── frontend/          Vue 3 前端工程
├── tests/             单元测试与接口测试
└── requirements.txt
```

## 回测口径

- **交易假设**：`t` 日收盘产生信号，`t+1` 日开盘买入，`t+1+N` 日开盘卖出。
- **复权处理**：利用行情表里的 `close` 与 `pre_close` 推算后复权因子，消除除权除息日的价格跳空；若表中无 `pre_close` 列则退回未复权开盘价并给出提示。
- **涨停过滤**：按主板 10%、创业板/科创板 20%（创业板 2020-08-24 以后）、北交所 30% 计算涨停价，剔除 `t+1` 日一字涨停开盘的样本。
- **IC 与显著性**：采用截面 Spearman Rank IC，默认预测未来 5 个交易日累计收益；`t` 统计量使用 Newey-West 异方差自相关一致标准误（`lag = N - 1`）修正重叠样本偏差。
- **分组与换手**：每日截面等频分 10 组，组内等权日频调仓；多空方向按整段样本 IC 符号确定，换手率为多头组每日成分股变化比例。
- **衰减与半衰期**：计算 `K = 1..20` 个交易日的单日开盘收益 IC 与截面自相关，半衰期分别取 `|IC(K)| <= |IC(1)| / 2` 和 `autocorr <= 0.5` 的首次出现位置。

## ClickHouse 表结构约定

连接参数通过环境变量配置（`CLICKHOUSE_HOST`、`CLICKHOUSE_PORT`、`CLICKHOUSE_USER`、`CLICKHOUSE_PASSWORD`），默认连接本机 `localhost:8123` 的 `default` 用户。

- **行情表** `Market_data.data_day`：需包含 `dateTime`、`securityId`、`open`、`close`，建议包含 `pre_close`。
- **因子宽表** `Factor_data.*`：按 `dateTime`、`securityId` 组织，每个数值列为一个因子，服务启动时自动读取 `system.columns` 发现可用因子，按前缀路由到对应频率宽表（见 `app/settings.py`）。

## 运行方式

安装 Python 依赖并构建前端：

```bash
pip install -r requirements.txt

cd frontend
npm install
npm run build
cd ..
```

启动服务：

```bash
export CLICKHOUSE_PASSWORD="your_password"
uvicorn app.api:app --host 0.0.0.0 --port 8765
```

浏览器打开 `http://127.0.0.1:8765`。前端开发调试时可在 `frontend/` 下运行 `npm run dev`，Vite 已将 `/api` 代理到 `127.0.0.1:8765`。

没有 ClickHouse 时见下面的「样例数据」。

## 样例数据

环境变量 `DEMO=1` 时，接口用程序里生成的样例行情，不连数据库。依赖安装和前端构建同上。

```bash
DEMO=1 uvicorn app.api:app --host 127.0.0.1 --port 8765
```

Windows PowerShell：

```powershell
$env:DEMO = "1"
uvicorn app.api:app --host 127.0.0.1 --port 8765
```

浏览器打开 `http://127.0.0.1:8765`。启动时会先算几条样例因子，算完即可看到图。其余因子在列表里勾选后再回测。结果写在 `saved_results/`，改接真实库之前删掉这个目录。

## 测试

```bash
pip install pytest httpx scipy
pytest -v
```
