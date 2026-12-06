select 'bill_types' k, type v, count(*) n from unitokenhub.bills group by type
union all select 'ticket_status', status, count(*) from unitokenhub.tickets group by status
union all select 'ticket_cat', code, count(*) from unitokenhub.ticket_categories group by code
union all select 'model_status', status, count(*) from unitokenhub.ai_models group by status
union all select 'card_status', status, count(*) from unitokenhub.card_passwords group by status
union all select 'user_role', role, count(*) from unitokenhub.users group by role;

select id, ticket_id, reply_id, image from unitokenhub.ticket_images order by id;

select id, code, name, status, input_price, output_price, cached_input_price, per_image_price,
       api_model_id, category_id, provider_id
from unitokenhub.ai_models where status = 'active' order by id;

select model_id, account_id, is_enabled, weight, cost_input_price, cost_output_price, cost_cached_input_price
from unitokenhub.model_upstream_accounts order by model_id, weight desc;
