# Changelog

## 1.0.0 (2026-12-03)

- Initial ISLI v2.0 Universal Skill Runtime release for `pos.wan.ma`.
- Added SaaS Admin tools for stores (`/companies`), currencies (`/currencies`), stocks (`/stocks`), users (`/users`), audit logs (`/audit-logs`), and reports (`/reports/*`).
- Excluded destructive delete operations (`delete_currency`, `delete_stock`).
- Implemented `X-Internal-Auth` JWT verification and cached `POST /auth/login` service-account authentication with automatic `401` refresh.
