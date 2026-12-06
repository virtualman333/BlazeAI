select m.code, m.status, c.name as category,
       m.input_price, m.output_price, m.per_image_price,
       group_concat(concat(a.name, '/', b.is_enabled) order by b.weight desc, a.id separator ' | ') as accounts
from unitokenhub.ai_models m
join unitokenhub.model_categories c on c.id = m.category_id
left join unitokenhub.model_upstream_accounts b on b.model_id = m.id
left join unitokenhub.upstream_accounts a on a.id = b.account_id
where c.name in ('大语言模型','视觉模型','图像生成')
group by m.id
order by m.status, m.id;

select 'bills_zero_amount' k, count(*) n from unitokenhub.bills where amount = 0
union all select 'bills_missing_user', count(*) from unitokenhub.bills b
  left join unitokenhub.users u on u.id = b.user_id where u.id is null;
