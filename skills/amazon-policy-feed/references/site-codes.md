# 站点代码

`linkfox` provider 使用以下站点代码（大写）。`public` provider 不使用站点代码，它的来源是亚马逊全球开店中文资讯，不是站点级后台通知。

| 代码 | 站点 | 代码 | 站点 |
|---|---|---|---|
| `US` | 美国 | `JP` | 日本 |
| `UK` | 英国 | `AU` | 澳大利亚 |
| `BE` | 比利时 | `BR` | 巴西 |
| `CA` | 加拿大 | `EG` | 埃及 |
| `FR` | 法国 | `DE` | 德国 |
| `IN` | 印度 | `IT` | 意大利 |
| `MX` | 墨西哥 | `NL` | 荷兰 |
| `PL` | 波兰 | `SA` | 沙特阿拉伯 |
| `SG` | 新加坡 | `ES` | 西班牙 |
| `SE` | 瑞典 | `TR` | 土耳其 |
| `AE` | 阿联酋 | `ZA` | 南非 |
| `IE` | 爱尔兰 | | |

## Seller Central 域名

`sellercentral` provider 使用下列域名；`linkfox` 只使用代码，不需要域名。

| 代码 | 域名 | 代码 | 域名 |
|---|---|---|---|
| `US` | `sellercentral.amazon.com` | `CA` | `sellercentral.amazon.ca` |
| `MX` | `sellercentral.amazon.com.mx` | `BR` | `sellercentral.amazon.com.br` |
| `UK` | `sellercentral.amazon.co.uk` | `DE` | `sellercentral.amazon.de` |
| `FR` | `sellercentral.amazon.fr` | `IT` | `sellercentral.amazon.it` |
| `ES` | `sellercentral.amazon.es` | `NL` | `sellercentral.amazon.nl` |
| `SE` | `sellercentral.amazon.se` | `PL` | `sellercentral.amazon.pl` |
| `BE` | `sellercentral.amazon.com.be` | `IE` | `sellercentral.amazon.ie` |
| `EG` | `sellercentral.amazon.eg` | `ZA` | `sellercentral.amazon.co.za` |
| `TR` | `sellercentral.amazon.com.tr` | `SG` | `sellercentral.amazon.sg` |
| `AE` | `sellercentral.amazon.ae` | `SA` | `sellercentral.amazon.sa` |
| `IN` | `sellercentral.amazon.in` | `JP` | `sellercentral.amazon.co.jp` |
| `AU` | `sellercentral.amazon.com.au` | | |

## 注意

- 代码是 `UK`，不是 `GB`。
- 欧洲多国站点是分开的代码（`DE`、`FR`、`IT`、`ES`、`NL`、`BE`、`PL`、`SE`、`IE`）；用户说“欧洲站”时，需要确认具体国家，或者分别查。
- `sellercentral` 的站点筛选是页面级：每个域名对应一个站点的“计划政策变更”页。`linkfox` 的站点筛选仅对部分资讯类型生效；部分资讯不区分站点，始终返回。
- 不属于上述列表的站点，用 `public` provider 或直接查该站点的卖家平台帮助页。
