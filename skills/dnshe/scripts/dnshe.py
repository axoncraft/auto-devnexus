# -*- coding: utf-8 -*-
"""DNSHE 免费域名 API CLI（零依赖，标准库 urllib）。

凭据：~/.dnshe/config.json（可用 DNSHE_CONFIG 或 DNSHE_DATA_DIR 重定向）
    {"api_key": "cfsd_xxx", "api_secret": "xxx"}
环境变量 DNSHE_API_KEY / DNSHE_API_SECRET 优先于配置文件。

命令：
    domains            列子域名（支持搜索/过滤/排序/翻页）
    domain <id>        子域名详情（含 DNS 记录）
    domain-register    注册子域名
    domain-renew       续期子域名（可能扣余额）
    domain-delete      删除子域名（连带 DNS 记录）
    dns <id>           列 DNS 记录
    dns-create         新增 DNS 记录
    dns-update         修改 DNS 记录
    dns-delete         删除 DNS 记录
    quota              查询配额
    keys               列出 API Key
    whois <domain>     WHOIS 查询（公开接口）
    raw                任意端点原始调用
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://api005.dnshe.com/index.php"
MODULE = "domain_hub"
TIMEOUT = 60
DEFAULT_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)


def _utf8_stdout():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass


def _s(value, default="-"):
    if value is None or value == "":
        return default
    return str(value)


def _mask(value):
    if not value:
        return "-"
    value = str(value)
    if len(value) <= 12:
        return value[:4] + "***"
    return value[:9] + "..." + value[-4:]


def _err_text(payload, fallback=""):
    code = payload.get("error_code") or "unknown"
    msg = payload.get("message") or payload.get("error") or fallback
    details = payload.get("details") or {}
    extra = (" " + json.dumps(details, ensure_ascii=False)) if details else ""
    return "DNSHE 报错[%s]: %s%s" % (code, msg, extra)


def load_conf():
    data_dir = Path(os.environ.get("DNSHE_DATA_DIR") or Path.home() / ".dnshe")
    conf_path = Path(os.environ.get("DNSHE_CONFIG") or data_dir / "config.json")
    conf = {}
    if conf_path.is_file():
        conf = json.loads(conf_path.read_text(encoding="utf-8-sig"))
    key = (os.environ.get("DNSHE_API_KEY") or conf.get("api_key") or "").strip()
    secret = (os.environ.get("DNSHE_API_SECRET") or conf.get("api_secret") or "").strip()
    return {"api_key": key, "api_secret": secret, "config_path": str(conf_path)}


def get_client(require=True):
    conf = load_conf()
    if require and not (conf["api_key"] and conf["api_secret"]):
        raise SystemExit(
            "缺少凭据。写入 %s 的 api_key / api_secret，或设置环境变量 "
            "DNSHE_API_KEY 与 DNSHE_API_SECRET" % conf["config_path"]
        )
    return DNSHE(conf["api_key"], conf["api_secret"])


class DNSHE:
    def __init__(self, key, secret):
        self.key = key or ""
        self.secret = secret or ""

    def call(self, endpoint, action=None, method="GET", params=None, body=None, auth=True):
        query = {"m": MODULE, "endpoint": endpoint}
        if action:
            query["action"] = action
        for key, value in (params or {}).items():
            if value is not None:
                query[key] = value
        url = API + "?" + urllib.parse.urlencode(query)
        data = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
        req = urllib.request.Request(url, data=data, method=method)
        if auth and self.key and self.secret:
            req.add_header("X-API-Key", self.key)
            req.add_header("X-API-Secret", self.secret)
        req.add_header("Content-Type", "application/json")
        req.add_header("User-Agent", os.environ.get("DNSHE_USER_AGENT") or DEFAULT_UA)
        req.add_header("Accept", "application/json, text/plain, */*")
        req.add_header("Accept-Language", "en-US,en;q=0.9")
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
                raw = resp.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")
            try:
                payload = json.loads(detail)
            except ValueError:
                payload = None
            if payload:
                raise SystemExit(_err_text(payload, fallback="HTTP %s" % exc.code))
            raise SystemExit("HTTP %s: %s" % (exc.code, detail[:500]))
        except urllib.error.URLError as exc:
            raise SystemExit("网络错误：%s" % exc.reason)
        if not raw.strip():
            return {}
        payload = json.loads(raw)
        if not payload.get("success", True):
            raise SystemExit(_err_text(payload))
        return payload


def _print_records(records):
    for rec in records:
        print("%-6s %-38s %-40s ttl=%-6s prio=%-4s id=%s" % (
            _s(rec.get("type")),
            _s(rec.get("name")),
            _s(rec.get("content")),
            _s(rec.get("ttl")),
            _s(rec.get("priority")),
            _s(rec.get("id")),
        ))


def cmd_domains(api, args):
    per_page = max(1, min(500, args.per_page))
    items = []
    page = max(1, args.page)
    while True:
        payload = api.call(
            "subdomains", "list",
            params={
                "page": page,
                "per_page": per_page,
                "search": args.search,
                "rootdomain": args.rootdomain,
                "status": args.status,
                "sort_by": args.sort_by,
                "sort_dir": args.sort_dir,
                "fields": args.fields,
            },
        )
        batch = payload.get("subdomains") or []
        items.extend(batch)
        if not args.all or not batch:
            break
        pagination = payload.get("pagination") or {}
        if not pagination.get("has_more"):
            break
        page += 1
        if page > 1000:
            print("翻页超过 1000 页，已停止", file=sys.stderr)
            break
    if args.json:
        print(json.dumps({"count": len(items), "subdomains": items}, ensure_ascii=False, indent=2))
        return 0
    print("== %d 个子域名 ==" % len(items))
    for item in items:
        expires = item.get("expires_at") or ("永不过期" if item.get("never_expires") else "-")
        print("%-8s %-38s %-10s %s" % (
            _s(item.get("id")),
            _s(item.get("full_domain")),
            _s(item.get("status")),
            expires,
        ))
    return 0


def cmd_domain(api, args):
    payload = api.call("subdomains", "get", params={"subdomain_id": args.id})
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0
    sub = payload.get("subdomain") or {}
    print("%s  id=%s  状态=%s" % (
        _s(sub.get("full_domain")), _s(sub.get("id")), _s(sub.get("status"))))
    expires = sub.get("expires_at") or ("永不过期" if sub.get("never_expires") else "-")
    print("创建: %s  更新: %s  到期: %s" % (
        _s(sub.get("created_at")), _s(sub.get("updated_at")), expires))
    records = payload.get("dns_records") or []
    print("DNS 记录: %d 条" % int(payload.get("dns_count") or len(records)))
    _print_records(records)
    return 0


def cmd_domain_register(api, args):
    payload = api.call("subdomains", "register", method="POST", body={
        "subdomain": args.subdomain,
        "rootdomain": args.rootdomain,
    })
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0
    print("已注册 %s  id=%s" % (
        _s(payload.get("full_domain"), args.subdomain + "." + args.rootdomain),
        _s(payload.get("subdomain_id")),
    ))
    return 0


def cmd_domain_delete(api, args):
    if not args.yes:
        raise SystemExit("删除子域名会连带删除全部 DNS 记录，不可逆。确认要删请加 --yes")
    payload = api.call("subdomains", "delete", method="POST", body={"subdomain_id": args.id})
    print("已删除 %s  id=%s  连带删除 DNS 记录 %s 条" % (
        _s(payload.get("full_domain")),
        _s(payload.get("subdomain_id")),
        _s(payload.get("dns_records_deleted")),
    ))
    return 0


def cmd_domain_renew(api, args):
    if not args.yes:
        raise SystemExit("续期可能从余额扣费。确认要续请加 --yes")
    payload = api.call("subdomains", "renew", method="POST", body={"subdomain_id": args.id})
    print("%s 续期成功：%s -> %s  扣费=%s  剩余=%s 天" % (
        _s(payload.get("subdomain")),
        _s(payload.get("previous_expires_at")),
        _s(payload.get("new_expires_at")),
        _s(payload.get("charged_amount")),
        _s(payload.get("remaining_days")),
    ))
    return 0


def cmd_dns(api, args):
    payload = api.call("dns_records", "list", params={"subdomain_id": args.id})
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0
    records = payload.get("records") or []
    print("== subdomain_id=%s  %d 条记录 ==" % (args.id, len(records)))
    _print_records(records)
    return 0


def cmd_dns_create(api, args):
    rtype = args.type.upper()
    body = {"subdomain_id": args.id, "type": rtype}
    if args.name:
        body["name"] = args.name
    if args.ttl is not None:
        body["ttl"] = args.ttl
    if args.priority is not None:
        body["priority"] = args.priority
    if args.line:
        body["line"] = args.line
    if args.port is not None:
        body["record_port"] = args.port
    if args.weight is not None:
        body["record_weight"] = args.weight
    if args.target:
        body["record_target"] = args.target
    if args.caa_flag is not None:
        body["caa_flag"] = args.caa_flag
    if args.caa_tag:
        body["caa_tag"] = args.caa_tag
    if args.caa_value:
        body["caa_value"] = args.caa_value
    if args.content:
        body["content"] = args.content
    if rtype == "SRV":
        if not args.content and (args.target is None or args.port is None):
            raise SystemExit("SRV 记录要么给 --content，要么同时给 --target 与 --port")
    elif rtype == "CAA":
        if not args.content and not args.caa_value:
            raise SystemExit("CAA 记录要么给 --content，要么给 --caa-value（可配 --caa-tag/--caa-flag）")
    elif not args.content:
        raise SystemExit("%s 记录必须给 --content" % rtype)
    payload = api.call("dns_records", "create", method="POST", body=body)
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0
    print("已创建 %s  id=%s  record_id=%s" % (
        rtype, _s(payload.get("id")), _s(payload.get("record_id"))))
    return 0


def cmd_dns_update(api, args):
    if args.id is None and not args.record_id:
        raise SystemExit("必须给 --id（推荐）或 --record-id")
    body = {}
    if args.id is not None:
        body["id"] = args.id
    if args.record_id:
        body["record_id"] = args.record_id
    optional = [
        ("type", args.type.upper() if args.type else None),
        ("name", args.name),
        ("content", args.content),
        ("ttl", args.ttl),
        ("priority", args.priority),
        ("line", args.line),
        ("record_port", args.port),
        ("record_weight", args.weight),
        ("record_target", args.target),
        ("caa_flag", args.caa_flag),
        ("caa_tag", args.caa_tag),
        ("caa_value", args.caa_value),
    ]
    changed = False
    for key, value in optional:
        if value is not None:
            body[key] = value
            changed = True
    if not changed:
        raise SystemExit("没有要改的字段")
    payload = api.call("dns_records", "update", method="POST", body=body)
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0
    print("已更新 id=%s  record_id=%s" % (
        _s(payload.get("id")), _s(payload.get("record_id"))))
    return 0


def cmd_dns_delete(api, args):
    if not args.yes:
        raise SystemExit("删除 DNS 记录不可逆，确认要删请加 --yes")
    if args.id is None and not args.record_id:
        raise SystemExit("必须给 --id（推荐）或 --record-id")
    body = {}
    if args.id is not None:
        body["id"] = args.id
    if args.record_id:
        body["record_id"] = args.record_id
    api.call("dns_records", "delete", method="POST", body=body)
    print("已删除 id=%s record_id=%s" % (_s(args.id), _s(args.record_id)))
    return 0


def cmd_quota(api, args):
    payload = api.call("quota")
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0
    quota = payload.get("quota") or {}
    print("配额：已用 %s / 总计 %s（基础 %s + 邀请 %s），可用 %s" % (
        _s(quota.get("used")),
        _s(quota.get("total")),
        _s(quota.get("base")),
        _s(quota.get("invite_bonus")),
        _s(quota.get("available")),
    ))
    return 0


def cmd_keys(api, args):
    payload = api.call("keys", "list")
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0
    keys = payload.get("keys") or []
    print("== %d 个 API Key ==" % len(keys))
    for key in keys:
        print("%-4s %-24s %-22s %-8s req=%-6s last=%s" % (
            _s(key.get("id")),
            _s(key.get("key_name")),
            _mask(key.get("api_key")),
            _s(key.get("status")),
            _s(key.get("request_count")),
            _s(key.get("last_used_at")),
        ))
    return 0


def cmd_whois(api, args):
    payload = api.call("whois", params={"domain": args.domain}, auth=not args.no_auth)
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0
    if payload.get("registered") is False or payload.get("status") == "unregistered":
        print("%s 未注册" % _s(payload.get("domain"), args.domain))
        return 0
    print("域名: %s" % _s(payload.get("domain"), args.domain))
    print("状态: %s" % _s(payload.get("status")))
    print("注册: %s  到期: %s" % (
        _s(payload.get("registered_at")), _s(payload.get("expires_at"))))
    nameservers = payload.get("nameservers") or payload.get("name_servers") or []
    print("NS: %s" % (", ".join(nameservers) if nameservers else "-"))
    if payload.get("registrant_email"):
        print("注册邮箱: %s" % payload["registrant_email"])
    rate_limit = payload.get("rate_limit") or {}
    if rate_limit:
        print("剩余额度: %s/%s" % (_s(rate_limit.get("remaining")), _s(rate_limit.get("limit"))))
    return 0


def cmd_raw(api, args):
    params = {}
    for item in args.param:
        if "=" not in item:
            raise SystemExit("--param 需要 K=V 形式：%s" % item)
        key, value = item.split("=", 1)
        params[key] = value
    body = json.loads(args.data) if args.data else None
    payload = api.call(
        args.endpoint, args.action, method=args.method,
        params=params, body=body, auth=not args.no_auth,
    )
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def build_parser():
    parser = argparse.ArgumentParser(description="DNSHE 免费域名 API CLI")
    sub = parser.add_subparsers(dest="cmd")

    p = sub.add_parser("domains", help="列出子域名")
    p.add_argument("--page", type=int, default=1)
    p.add_argument("--per-page", type=int, default=100, dest="per_page")
    p.add_argument("--search")
    p.add_argument("--rootdomain")
    p.add_argument("--status", help="状态过滤；实际返回值可能是 active/Registered 等，原样透传")
    p.add_argument("--sort-by", dest="sort_by", help="id/created_at/updated_at/expires_at/subdomain")
    p.add_argument("--sort-dir", dest="sort_dir", choices=["asc", "desc"])
    p.add_argument("--fields", help="逗号分隔，如 id,subdomain,status")
    p.add_argument("--all", action="store_true", help="自动翻页取全部")
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("domain", help="子域名详情（含 DNS 记录）")
    p.add_argument("id", type=int)
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("domain-register", help="注册子域名")
    p.add_argument("subdomain")
    p.add_argument("rootdomain")
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("domain-delete", help="删除子域名（连带 DNS 记录）")
    p.add_argument("id", type=int)
    p.add_argument("--yes", action="store_true")

    p = sub.add_parser("domain-renew", help="续期子域名（可能扣余额）")
    p.add_argument("id", type=int)
    p.add_argument("--yes", action="store_true")

    p = sub.add_parser("dns", help="列出某子域名的 DNS 记录")
    p.add_argument("id", type=int, help="subdomain_id")
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("dns-create", help="新增 DNS 记录")
    p.add_argument("id", type=int, help="subdomain_id")
    p.add_argument("--type", required=True, help="A/AAAA/CNAME/MX/TXT/NS/SRV/CAA")
    p.add_argument("--name", help="@ 或留空表示当前子域名本身")
    p.add_argument("--content")
    p.add_argument("--ttl", type=int)
    p.add_argument("--priority", type=int)
    p.add_argument("--line")
    p.add_argument("--port", type=int)
    p.add_argument("--weight", type=int)
    p.add_argument("--target")
    p.add_argument("--caa-flag", type=int, dest="caa_flag")
    p.add_argument("--caa-tag", dest="caa_tag")
    p.add_argument("--caa-value", dest="caa_value")
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("dns-update", help="修改 DNS 记录")
    p.add_argument("--id", type=int, help="内部记录 id（推荐）")
    p.add_argument("--record-id", dest="record_id", help="云厂商 record_id")
    p.add_argument("--type")
    p.add_argument("--name")
    p.add_argument("--content")
    p.add_argument("--ttl", type=int)
    p.add_argument("--priority", type=int)
    p.add_argument("--line")
    p.add_argument("--port", type=int)
    p.add_argument("--weight", type=int)
    p.add_argument("--target")
    p.add_argument("--caa-flag", type=int, dest="caa_flag")
    p.add_argument("--caa-tag", dest="caa_tag")
    p.add_argument("--caa-value", dest="caa_value")
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("dns-delete", help="删除 DNS 记录")
    p.add_argument("--id", type=int)
    p.add_argument("--record-id", dest="record_id")
    p.add_argument("--yes", action="store_true")

    p = sub.add_parser("quota", help="查询配额")
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("keys", help="列出 API Key")
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("whois", help="WHOIS 查询（公开接口）")
    p.add_argument("domain")
    p.add_argument("--no-auth", dest="no_auth", action="store_true")
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("raw", help="任意端点调用")
    p.add_argument("endpoint", help="subdomains/dns_records/keys/quota/whois/permanent_upgrade")
    p.add_argument("action", nargs="?")
    p.add_argument("--method", default="GET", choices=["GET", "POST", "PUT", "PATCH", "DELETE"])
    p.add_argument("--param", action="append", default=[], metavar="K=V")
    p.add_argument("--data", help="JSON body")
    p.add_argument("--no-auth", dest="no_auth", action="store_true")

    return parser


def main():
    _utf8_stdout()
    parser = build_parser()
    args = parser.parse_args()
    if not args.cmd:
        parser.print_help()
        return 2
    need_auth = args.cmd != "whois" and not (args.cmd == "raw" and args.no_auth)
    api = get_client(require=need_auth)
    handlers = {
        "domains": cmd_domains,
        "domain": cmd_domain,
        "domain-register": cmd_domain_register,
        "domain-delete": cmd_domain_delete,
        "domain-renew": cmd_domain_renew,
        "dns": cmd_dns,
        "dns-create": cmd_dns_create,
        "dns-update": cmd_dns_update,
        "dns-delete": cmd_dns_delete,
        "quota": cmd_quota,
        "keys": cmd_keys,
        "whois": cmd_whois,
        "raw": cmd_raw,
    }
    return handlers[args.cmd](api, args)


if __name__ == "__main__":
    sys.exit(main())
