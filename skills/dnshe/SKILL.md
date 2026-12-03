---
name: dnshe
description: DNSHE 免费域名管理。查子域名与配额、注册/续期/删除子域名、DNS 记录增删改查、WHOIS 与 API Key 列表，以及任意端点原始调用。当用户提到 DNSHE、免费域名、us.ci / cn.mt 子域名、给免费域名加 A/CNAME/TXT 记录、免费域名续期或删除时使用。
---

# DNSHE（REST API + 脚本）

DNSHE 提供免费二级域名（根域如 `us.ci`、`cn.mt`），底层对接 Cloudflare 等 DNS 供应商。API V2 是普通的 Key + Secret 请求头鉴权，适合封装成脚本；这里不依赖任何第三方库。

## 链路

- 脚本：`skills/dnshe/scripts/dnshe.py`（零依赖 urllib）
- 凭据：`~/.dnshe/config.json` → `{"api_key": "cfsd_...", "api_secret": "..."}`
- 环境变量 `DNSHE_API_KEY` / `DNSHE_API_SECRET` 优先于配置文件；`DNSHE_CONFIG` 或 `DNSHE_DATA_DIR` 可把配置挪到别处
- API 基址：`https://api005.dnshe.com/index.php?m=domain_hub`
- 鉴权：`X-API-Key` 与 `X-API-Secret` 请求头（V2 已禁用 URL 与 body 传参）
- Key 申请：客户区「免费域名管理 → API 管理 → 创建 API Key」，secret 只显示一次

## 用法

```powershell
$py = "skills/dnshe/scripts/dnshe.py"

python $py domains --all                          # 全部子域名
python $py domains --search axon --rootdomain cc.cd  # 搜索 + 过滤
python $py domains --rootdomain us.ci --per-page 50
python $py domain 123                             # 详情（含 DNS 记录）
python $py domain-register myapp us.ci            # 注册
python $py domain-renew 123 --yes                 # 续期（可能扣余额）
python $py domain-delete 123 --yes                # 删除（连带全部 DNS 记录）

python $py dns 123                                # 列记录
python $py dns-create 123 --type A --name '@' --content 1.2.3.4
python $py dns-create 123 --type CNAME --name www --content target.example.com
python $py dns-create 123 --type MX --name '@' --content mail.example.com --priority 10
python $py dns-create 123 --type TXT --name '@' --content "v=spf1 -all"
python $py dns-create 123 --type SRV --name _sip._tcp --port 5060 --target sip.example.com --priority 10 --weight 5
python $py dns-update --id 456 --content 5.6.7.8
python $py dns-delete --id 456 --yes

python $py quota                                  # 配额
python $py keys                                   # API Key 列表（key 打码）
python $py whois foo.us.ci                        # WHOIS（公开接口）
python $py raw subdomains list --param page=1 --param per_page=50
python $py raw dns_records list --param subdomain_id=123
```

列表类命令都支持 `--json` 输出原始结构，方便交给下游处理。

## 铁律

1. **删除子域名会连带删掉它名下所有 DNS 记录**，不可逆；`domain-delete` 与 `dns-delete` 必须显式加 `--yes`。
2. **续期可能从余额扣费**，响应里的 `charged_amount` 是实际扣款；`domain-renew` 同样要求 `--yes`，先确认续期窗口再动手。
3. 记录定位优先用内部 `id`（`dns` 列表返回的），`record_id` 是云厂商侧标识，换供应商可能变化。
4. 改完解析不要立刻断言生效，DNS 有 TTL 缓存；验证用 `nslookup 名字 1.1.1.1`。
5. API Key 的 secret 只在创建或重置时显示一次。本脚本刻意不提供 `keys create/regenerate`，这类操作去客户区做，避免 secret 落进 shell 历史；`keys` 只做列表且默认打码。
6. 速率限制：文档开头写 30 次/分钟，错误码段落写 60 次/分钟，按更保守的 30 次/分钟对待；`domains --all` 已按页串行请求，不要并发压测。

## 已知坑

1. V2 起 `api_key` / `api_secret` 不能放 URL 或请求体，只认 `X-API-Key` / `X-API-Secret` 头。
2. `subdomains list` 默认 200 条/页，最大 500；`include_total=1` 会执行 COUNT，大账号慢，日常判断翻页用 `pagination.has_more`。
3. `name` 传 `@` 或留空表示子域名本身，也支持传完整域名。
4. NS 记录可能被后台 `disable_ns_management` 拒绝；SRV / CAA 可以用结构化参数拼装，也可以直接给 `content`。
5. 错误统一结构是 `success=false` + `error_code`；脚本会把 `error_code` / `message` / `details` 一并打出来，排错先看错误码（401 凭据、403 IP 白名单或 API 关闭、429 配额或限速、502 上游失败）。
6. WHOIS 默认公开，但系统开启强制鉴权时必须带 Key；脚本有凭据就带，`--no-auth` 可强制匿名。
7. 免费域名有续期窗口与宽限期，`renew` 的几个 403/422/402 错误码分别对应「未开放续期」「赎回期需人工」「余额不足」，不是脚本问题。
8. PowerShell 下根名要写成 `--name '@'`；裸 `@` 会被当成 splatting 操作符，命令直接语法报错。

## 实测（2026-12-03）

- 账号内子域名：`axoncraft.cc.cd`（id `6474017685`，状态 `Registered`，到期 2027-12-03），配额 1/3。
- 域名管理：`domains --all`、`domain <id>`、`quota`、`whois example.com`、`keys` 均返回 `success=true`；`domain-register zbg-apitest-1203 cc.cd` 成功（id 3002917099），随后 `domain-delete --yes` 删除并确认列表恢复原状。
- DNS 记录：A 记录创建 → 更新（内容与 TTL 生效）→ 删除，TXT `@` 记录创建 → 删除，均通过；删除后 `dns` 回到 0 条。
- 重要坑：Cloudflare 前置会拦截 Python 默认 UA，返回 `HTTP 403: error code: 1010`；脚本已内置 Chrome UA（可用 `DNSHE_USER_AGENT` 覆盖），这是能跑通的关键。
- 更新记录后云厂商 `record_id` 会变、内部 `id` 不变，进一步确认应优先用内部 id。
- `status` 实际返回 `Registered`（首字母大写），`--status` 已改为原样透传。
