# Enterprise GIS agent

An operations agent for an ArcGIS Enterprise site. It inspects the portal, server machines, services, health and sharing, and writes an admin report. It plans publishing and suggests a base deployment. It reads by default. Any write needs an approval the operator records for that exact change. Runs offline on a sample site with no key; a thin read-only adapter can point it at a live site.

## Quick start

```bash
python3 -m enterprise_gis_agent "full review of the site"
python3 -m enterprise_gis_agent "architecture for 1500 users" --hosted-layers 20 --tile-cache
python3 -m unittest          # 33 tests, standard library only
```

Live site (reads only): set `ENTERPRISE_GIS_URL` and `ENTERPRISE_GIS_TOKEN` in the environment, then add `--live`. The token is sent in a header and is never written to output or the audit trail.

## Chapter-to-module mapping

| Source | Chapter | Module |
| --- | --- | --- |
| Handbook | ch.4 reference architecture, plane contracts | `contracts.py`, `cli.py` wiring (planner, loop, gateway, adapter) |
| Handbook | ch.5 state and idempotency | `gateway.py` (`idempotency_key`, replay), run state in `loop.py` |
| Handbook | ch.9 tool contracts | `contracts.py` (`TOOLS`, `validate`) |
| Handbook | ch.14 memory | run-scoped state only; no long-term memory in this build |
| Handbook | ch.17 agent loop, tools, gateways | `gateway.py`, `tools.py`, `adapter.py` |
| Handbook | ch.18 bounded loops | `loop.py` (`Limits`, stall handling, two end states) |
| Handbook | ch.21 policy and permissions | `policy.py` (read by default; write needs operator approval) |
| Handbook | ch.23 evaluation and observability | `audit.py` (hash-chained trail), `tests/` |
| Enterprise | ch.2 base deployment, ch.5 server roles | `tools.inspect_inventory`, `tools.recommend_architecture` |
| Enterprise | ch.3 deploying, Web Adaptor, federation | `tools.recommend_architecture`, `knowledge.py` |
| Enterprise | ch.4 security | `knowledge.py`, security row of the recommendation |
| Enterprise | ch.6 portal, ch.7 users | `tools.inspect_inventory` (portal and user counts) |
| Enterprise | ch.8 content and sharing | `tools.audit_sharing` |
| Enterprise | ch.9 to ch.11 publishing, data stores | `tools.plan_publish`, `knowledge.py` |
| Enterprise | ch.16 performance, ch.17 troubleshooting | `tools.check_service_health` |
| Enterprise | ch.18 backup, ch.19 to ch.20 patching, upgrades | recommendation rows and `knowledge.py` |

Knowledge notes are short summaries in our own words, each tied to its chapter. No book text is included, and the book files are not in this repository.

## Files

- `enterprise_gis_agent/` the agent: contracts, policy, audit, gateway, loop, planner, tools, adapter, report, knowledge, CLI
- `enterprise_gis_agent/sample_inventory.json` invented sample site used offline
- `tests/` unit tests and loop checks

## Not verified

- Not tested against a real ArcGIS Enterprise server. The live adapter's endpoint paths and header use are from the public REST layout and need checking on a real site.
- The sample site is invented. Architecture sizing is a starting point, not official sizing.

---

# بالعربية (ملخص)

وكيل لعمليات موقع ArcGIS Enterprise. يفحص البوابة وخوادم الموقع والخدمات وحالتها وصلاحيات المشاركة، ويكتب تقريراً للمسؤول، ويقترح خطة للنشر وبنية الإيواء الأساسية. يقرأ فقط افتراضياً، وأي تعديل يحتاج موافقة صريحة من المشغّل على التغيير نفسه. يعمل بدون اتصال أو مفتاح على موقع تجريبي، ويمكن توصيله بموقع حقيقي للقراءة فقط.

- الأوامر: `python3 -m enterprise_gis_agent "مراجعة كاملة للموقع"` ثم `python3 -m unittest` للاختبارات.
- الربط بموقع حقيقي يتم بالقراءة فقط عبر متغيري البيئة `ENTERPRISE_GIS_URL` و`ENTERPRISE_GIS_TOKEN` مع الخيار `--live`.
- لم يُختبر بعد على خادم ArcGIS Enterprise حقيقي.
