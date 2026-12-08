# 弧读 · 电车博物馆驾驶台旧式指针读数标定

为离线驾驶台示教表生成顺逆两张刻度，评估回差并留存独立盲点见证。全部样本是合成教具数据。

河湾有轨车展馆有三名教具维护人员。旧指针在空行程中回落很慢，装配员各自拍不同方向的图，馆内志愿者过去只拿一条平均刻度。来回路径不同、照片读数会轻微颠倒、改针后旧见证可能仍留在展牌，都是交班时需要核实的问题。本工具将同一批转速阶点的顺逆角度保存在不同曲线，校核双向回差，并给策展人员出示可追溯刻度清单。

| 模块 | 业务 |
|---|---|
| 教具台档案 | 登录查看资产，记录表盘角度范围、转速范围和回差容许值。 |
| 双向测绘 | 按真实上行与下行顺序登记阶点，保留照片和定位销来源。更新一个方向时保留另一个方向的有效版本。 |
| 刻度拟合 | Worker 分别做加权保序回归。两张表使用相同转速网格，输出两方向最大差与拟合误差。 |
| 盲点见证与上展 | 见证人先只拿到两个未参与拟合的转速。双向读数全部合格后固化版本并发布展牌刻度。 |

## 启动

```sh
cp .env.example .env
docker compose config --quiet
docker compose up -d --build --wait
docker compose exec -T backend python -m scripts.seed_demo
```

网关 `http://127.0.0.1:18471`，直连 `19471`，PostgreSQL `17971`，OpenAPI 为 `GET /openapi.json`。凭据、端口和种子开关见 `.env.example`，机外部署使用独立口令与 JWT 密钥。

| 用户 | 演示密码 | 操作 |
|---|---|---|
| viewer | viewer-hexin-demo | 查询档案、拟合摘要和已签发刻度。 |
| operator | operator-hexin-demo | 开设标定、登记顺逆阶点、发起拟合和检查工作曲线。 |
| admin | admin-hexin-demo | 登记表盘，领取和提交盲点，读取审计。签发前只能读取拟合摘要。 |

## 展厅工作日

1. 09:05 领取 `TRAM-17-ARC`，上限 100 rpm、175°，许可回差 6°。
2. 09:15 上行记录 `TS17-up-r1`，40 和 60 rpm 的照片读数为 67° 和 66°。
3. 09:30 下行记录 `TS17-down-before-reset`，拟合后最大回差为 12°，阻止见证。
4. 09:45 调整指针座并重新记录下降阶点，最大回差降至 3°。管理员领取 30 和 70 rpm 两个盲点。
5. 09:55 装配员再测一次下降相位，早先校准版上的盲点失效。新卡保持只给转速。
6. 10:20 见证人在独立教具台读出 30 rpm 的 50°/52° 和 70 rpm 的 97.5°/99.5°，允许展陈签发。
7. 10:35 展陈员取得 40 rpm 的双向刻度 66.5°/68.5° 和其他公共阶点。

## 模型

用 scikit-learn IsotonicRegression 分别拟合相同网格的顺逆曲线。定位销权重 3，照片 1，拟合为随转速不降的加权平方误差最小值。在公共节点检查最大绝对回差，超过该表限制或加权角度均方根误差超过 2.5°时要求调整。旧式弧面指针“上端涨得快、下端慢”，五点阶点之间的直线弦会让中段盲点偏离真实弧线五度以上；盲点从未用于拟合的两个相邻转速区间中取整数中点，卡值改由保单调的三次弧重建（not-a-knot 三次样条，查询段出现非单调时退回 PCHIP 保形插值，见 `domain/dial_curve.py`），对平滑凸弧的卡值误差可压到真实弧线半度以内。见证输入中每个方向必须在预测 ±2° 内，且实测双向差仍符合该表限制。两个盲点要一起提交，避免先提交一个点回看预期后再填另一点。盲点通过时把当时的公共阶点刻度作为签发快照冻结到该卡（`050_card_scale_issue.sql`），之后拟合重试或中断都不改写已发刻度与中段卡值；展陈只按同一张卡回查该快照。数据、方向、版本及卡片关联使结果可追溯。

| 接口 | 用途 |
|---|---|
| `GET/POST /dials` | 档案查看或登记 |
| `POST /dials/{id}/sessions` | 开设离线标定 |
| `POST /dial-sessions/{id}/sweeps/up`、`/sweeps/down` | 按采集方向报送 RPM 和角度 |
| `POST /dial-sessions/{id}/fit`、`GET /dial-analyses/{id}` | 异步拟合和工作版本 |
| `POST /dial-sessions/{id}/blind-card`、`POST /blind-cards/{id}/observations` | 双方向的盲点见证 |
| `GET /dial-sessions/{id}/scale-sheet`（可带 `?card_id=`） | 签发后取对照刻度，默认取本会话通过的那张卡的冻结签发结果 |
| `GET /blind-cards/{id}/scale-sheet` | 展陈只按同一张卡回查展牌刻度的签发快照 |

角色位置为 `core/access.py`、`migrations/001_core.sql`、`scripts/seed_demo.py` 和各路由。测量方向和来源见 `domain/contracts.py` 与 `migrations/020_directional_readings.sql`。拟合、盲卡及档案状态定义见 `migrations/010_dial_registry.sql`、`030_isotonic_results.sql`、`040_blind_witness.sql`、`050_card_scale_issue.sql` 及 `domain/analyses.py`、`domain/witness.py`、`domain/scale_sheet.py`。

五服务为 Nginx API 网关、FastAPI 后端、Python worker、PostgreSQL 16 与 Redis。领域实现位于 `backend/domain/`，持久化约束位于 `backend/migrations/`。本地修改后可重建 Compose；`docker compose down -v --remove-orphans` 清除演示数据。MIT License。
