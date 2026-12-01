# 考研数学一快速解法与分类训练 · 初版正式交付

**PDF 已通过排版验收，正文及源码正式冻结。** 10 个方法、10 道代表例题、112 道分类练习；41 页 A4。9 个专题通过指定交叉复核，1 个专题由交付会话完成数学复算。未核对官方答案，未实测提速；原始主标签计数不代表全部可用频率。

- [下载正式 PDF（Actions 构建产物 ZIP）](https://github.com/WD1-3/overleaf-projects/actions/runs/46578180229/artifacts/15452949496)：含实际 PDF、原始 build-report.json、41 张页面 PNG。需要有仓库访问权限，保留至 2026-12-15 04:49 UTC；W01会话亦提供直接PDF。
- [下载最终 LaTeX 完整源码 ZIP](math-one-shortcut-v1-latex.zip)：已同步通过构建的9个文件，可上传 Overleaf，选择 XeLaTeX、main.tex。
- [完整正文（Markdown）](初版.md) · [固定 XeLaTeX 工程](LaTeX/)
- [数学及结构验收](验收报告.md) · [逐页排版验收](排版验收.md) · [终稿数据](终稿内容.json)

## 最终编译验收（2026-12-01）

[专用 CI](https://github.com/WD1-3/overleaf-projects/actions/runs/46578180229)，输入 `e2649a2f843f278320c97f83ea53b29f86f794b7`。实际运行原 prepare.py 和 build.py --repeat 2；双次各41页，缺字0，超宽>1pt为0，文本及渲染一致，源文件未变。W08对同一产物完成41/41页逐页视觉检查；W01实际下载并核对原始构建报告和PDF SHA256。

PDF SHA256：`a5d975fedf33423b54cf208d7395d6ef6787811daa978bbb8d9a3432b753416a`（483295 字节）。源码ZIP blob：`73d8744a9711131047c402af07ab3c8ef9a890a8`（165544 字节），直接从通过构建的工程文件重新打包，不使用旧ZIP。PDF不另存仓库二进制；CI产物有期限，长期以仓库源码及正文为准。

第5、6、34、35页仍有均衡分页的留白，保留正常分区，不为压页改变模板、字号或数学内容。已消除孤立末项及短答框单独占整页等问题。正文、题量、固定模板不变。阶段状态为 content_ready=true、pdf_verified=true、completed=true。W08无需再次检查；本轮排版收尾结束，不再触发构建或研究。
