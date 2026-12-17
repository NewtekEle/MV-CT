# Core Job Card - "MV CORE" in the title (production) - for the administrator

Asked by: Newtek, 17 Dec 2026. Already live on newtektest (checked: WS-06819 MV -> "CORE JOB CARD - MV CORE",
WS-06954 LT -> "CORE JOB CARD"). Production login technical2 has no permission on Print Format, so this needs an
Administrator / System Manager login.

## Steps (about 2 minutes)

1. Open https://newtek.flowbitai.com/app/print-format/Core%20Job%20Card
2. In the HTML field, find this ONE line (search for `CORE JOB CARD</td>`):

```
		<tr><td colspan="3" class="c b">CORE JOB CARD</td></tr>
```

3. Replace that line with these three lines:

```
		{#- An MV core (its FG work order on an MV workstation) says so in the title (user, 17 Dec 2026). -#}
		{%- set mv_core = src and ((src.custom_workstation or "")|string|trim|upper in ["MVCT", "MVCT 11KV", "MVPT", "MVPT 11KV"]) %}
		<tr><td colspan="3" class="c b">CORE JOB CARD{% if mv_core %} - MV CORE{% endif %}</td></tr>
```

4. Save.

## Check

- Print WS-06782 with "Core Job Card": the title reads **CORE JOB CARD - MV CORE**.
- Print any LT core work order (e.g. WS-06954): the title still reads **CORE JOB CARD**.

Nothing else on the card changes. To undo, put the original single line back.
