select table_name, column_name, data_type
from information_schema.columns
where table_schema = 'unitokenhub'
  and table_name in ('users','api_keys','usage_logs','api_access_logs','bills','card_passwords',
                     'recharge_packages','tickets','ticket_replies','ticket_images','ticket_categories',
                     'email_config','ai_models','upstream_accounts','model_upstream_accounts')
order by table_name, ordinal_position;
