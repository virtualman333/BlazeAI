select id, name, protocol, is_active, is_available, left(last_error, 120) as last_error, updated_at
from unitokenhub.upstream_accounts order by id;

select id, name, smtp_host, smtp_port, use_ssl, use_tls, smtp_user, from_email, is_enabled,
       code_expire_minutes, code_resend_seconds
from unitokenhub.email_config;
