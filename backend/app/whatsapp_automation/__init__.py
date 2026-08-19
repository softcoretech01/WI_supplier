"""
WhatsApp inbound sales-automation package.

Self-contained, additive feature. Application state lives in the existing MySQL
`EtexHistory` database (MySQLBase); the ERP (`EtexLive`) is treated as read-only
master data and is never modified by this package.
"""
