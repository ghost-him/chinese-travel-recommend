# agents.md

## 机票查询（2026-11-26 验证）

- **不要用 12306 查机票。** 12306 网页端没有机票模块：登录成功后 `/otn/air/init` 仍返回 404；国际机票只在 App 内。此结论只记录在这里，不写进 skill。
- **国际/港澳台机票用携程网页列表**：
  `https://flights.ctrip.com/online/list/oneway-{dep}-{arr}?depdate=YYYY-MM-DD`
  实测匿名可查，页面直接给「航司 / 航班号 / 起降时刻 / 机场 / 历时 / ¥xxx 起 含税价」。
- **携程若弹登录框**：先问用户要不要登录。同意就用可见浏览器打开 `https://passport.ctrip.com/user/login` 让用户自己登录，登录后回列表继续；不同意就用公开网页价估价，标 `estimated` +「非实时报价」。
- **国内机票**继续用 `fetch_flight_fares.py`（同程国内列表，匿名、无需登录）。
- **写作原则**：skill 是说明书，只写“用什么、怎么查”；验证失败的过程和原因记录在本文件，不写进 skill。
