select m.id, m.code, m.name, m.status, m.input_price, m.output_price, m.cached_input_price,
       m.per_image_price, m.api_model_id, m.supports_streaming, m.supports_tools, m.supports_vision,
       p.name as provider, c.name as category
from unitokenhub.ai_models m
left join unitokenhub.model_providers p on p.id = m.provider_id
left join unitokenhub.model_categories c on c.id = m.category_id
order by m.id limit 20;

select id, name, base_url, protocol, is_active, is_available, max_rpm, max_tpm,
       concat(left(api_key, 6), '...', right(api_key, 4)) as key_masked, provider_id
from unitokenhub.upstream_accounts order by id;

select id, name from unitokenhub.model_providers order by id;

select id, name from unitokenhub.model_categories order by id;

select * from unitokenhub.invite_config\G
