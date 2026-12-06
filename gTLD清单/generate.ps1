$ErrorActionPreference = 'Stop'
$out = Join-Path (Get-Location) 'gTLD清单'
New-Item -ItemType Directory -Force -Path $out | Out-Null

$j = Invoke-RestMethod 'https://data.iana.org/TLD/v1/tlds.json'
$g = @($j.domains | Where-Object type -eq 'generic' | Sort-Object name)
$a = @($g | Where-Object status -eq 'active')
$r = @($g | Where-Object status -eq 'retired')
$stamp = $j.meta.generated

# ---------- CSV：全部 1265 个 generic 类型 TLD（active + retired） ----------
$rows = foreach ($d in $g) {
  [pscustomobject]@{
    tld              = '.' + $d.name
    status           = $d.status
    is_idn           = if ($d.name -like 'xn--*') { 'yes' } else { 'no' }
    script_code      = $d.script_code
    delegation_round = $d.annotations.delegation_round
    delegated_on     = $d.events.delegation
    manager          = $d.manager.organization
  }
}
$rows | Export-Csv -Path (Join-Path $out 'gTLD完整清单.csv') -NoTypeInformation -Encoding utf8

# ---------- Markdown ----------
$sb = [System.Text.StringBuilder]::new()
function Add-Line([string]$s = '') { [void]$sb.AppendLine($s) }

Add-Line '# gTLD（通用顶级域名）完整清单'
Add-Line ''
Add-Line "- 数据来源：[IANA TLD Registry Data](https://data.iana.org/TLD/v1/tlds.json)（源自 [IANA Root Zone Database](https://www.iana.org/domains/root/db)）"
Add-Line "- 源数据生成时间：$stamp"
Add-Line '- 统计口径：IANA 分类中 `type = generic` 的顶级域，与 ccTLD（国家/地区代码）、special-use、test 相区分'
Add-Line "- 合计：**$($g.Count)** 个 —— 在用（active）**$($a.Count)** 个，已退役（retired）**$($r.Count)** 个"
Add-Line ('- 在用 gTLD 中，国际化域名（IDN，punycode `xn--` 形式）**' + @($a | Where-Object name -like 'xn--*').Count + '** 个')
Add-Line "- 按申请轮次（在用）：pre-ICANN 7 / 2000 轮 7 / 2004 轮 8 / 2012 新 gTLD 轮 1103"
Add-Line ''
Add-Line '> 配套文件 `gTLD完整清单.csv` 含每个 TLD 的状态、管理机构、委派日期、申请轮次等字段。'
Add-Line ''

Add-Line '## 一、2012 年之前的 22 个「传统 gTLD」'
Add-Line ''
$meaning = @{
  com = '商业机构（1985，最初 6 个之一）'; net = '网络服务机构（1985）'; org = '非营利组织（1985）'
  edu = '美国教育机构（1985）'; gov = '美国政府（1985）'; mil = '美国军方（1985）'
  int = '国际条约组织（1988）'; aero = '航空运输业'; biz = '商业 / business'
  coop = '合作社'; info = '信息服务'; museum = '博物馆'; name = '个人姓名'
  pro = '专业人士（律师、会计师等）'; asia = '亚太地区'; cat = '加泰罗尼亚语言文化'
  jobs = '招聘 / 人力资源'; mobi = '移动设备与移动服务'; post = '邮政业（万国邮联）'
  tel = '电话号码 / 联系信息（DNS 存储）'; travel = '旅游业'; xxx = '成人内容（赞助类）'
}
Add-Line '| TLD | 用途 / 含义 | 申请轮次 | 管理机构 |'
Add-Line '| --- | --- | --- | --- |'
$legacy = @($a | Where-Object { $_.annotations.delegation_round -ne '2012' } | Sort-Object { $_.annotations.delegation_round }, name)
foreach ($d in $legacy) {
  Add-Line ('| .{0} | {1} | {2} | {3} |' -f $d.name, $meaning[$d.name], $d.annotations.delegation_round, $d.manager.organization)
}
Add-Line ''

Add-Line ('## 二、在用 gTLD 全表（按首字母分组，共 ' + $a.Count + ' 个）')
Add-Line ''
$letters = @($a | Where-Object name -notlike 'xn--*' | Group-Object { $_.name.Substring(0,1).ToUpper() } | Sort-Object Name)
foreach ($grp in $letters) {
  Add-Line ('### ' + $grp.Name)
  Add-Line ''
  $names = @($grp.Group | ForEach-Object { '`.' + $_.name + '`' })
  for ($i = 0; $i -lt $names.Count; $i += 8) {
    $end = [Math]::Min($i + 7, $names.Count - 1)
    Add-Line (($names[$i..$end] -join '、') + '、')
  }
  Add-Line ''
}

$idns = @($a | Where-Object name -like 'xn--*')
Add-Line ('## 三、在用 IDN gTLD（punycode 形式，共 ' + $idns.Count + ' 个）')
Add-Line ''
Add-Line '中文域名如 `.中国` / `.公司` / `.网络`，及其他非拉丁文字域名，在根区中以 punycode 记录：'
Add-Line ''
for ($i = 0; $i -lt $idns.Count; $i += 6) {
  $end = [Math]::Min($i + 5, $idns.Count - 1)
  Add-Line ((@($idns[$i..$end] | ForEach-Object { '`.' + $_.name + '`' }) -join '、') + '、')
}
Add-Line ''

Add-Line ('## 四、已退役（retired）gTLD，共 ' + $r.Count + ' 个')
Add-Line ''
for ($i = 0; $i -lt $r.Count; $i += 8) {
  $end = [Math]::Min($i + 7, $r.Count - 1)
  Add-Line ((@($r[$i..$end] | ForEach-Object { '`.' + $_.name + '`' }) -join '、') + '、')
}
Add-Line ''
Add-Line '## 五、参考链接'
Add-Line ''
Add-Line '- [IANA Root Zone Database](https://www.iana.org/domains/root/db)（可按 Generic / Country Code / Special Use / Test 及状态筛选）'
Add-Line '- [IANA TLD List（纯文本，当前已委派 TLD）](https://data.iana.org/TLD/tlds-alpha-by-domain.txt)'
Add-Line '- [IANA Files and Downloads](https://www.iana.org/domains/root/files)'

[System.IO.File]::WriteAllText((Join-Path $out 'gTLD完整清单.md'), $sb.ToString(), [System.Text.UTF8Encoding]::new($false))
"written: $($a.Count) active, $($r.Count) retired, $($g.Count) total"
