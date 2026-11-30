# 固定模板接口与编译

## 复用
1. 复制 `assets/template/` 的所有文件到空目录，保留 `elegantnote-local.cls`、`lecture-style.tex`、`leftbar-theme.tex`。
2. 修改 `main.tex` 中 `\LectureSetup{页眉左侧}{PDF文档标题}`，把已核定正文写进 `content.tex`，图像放 `figs/`。默认 A4 单栏。已有旧版完整 `main.tex` 可原样复制，额外添加 `\LectureSetup`；不需要转译正文。
3. 使用 `scripts/build.py` 或在该目录执行两遍 `xelatex -halt-on-error -no-shell-escape main.tex`。依赖：TeX Live（XeLaTeX、ctex、Fandol、newtxmath、fontspec、tcolorbox、TikZ、biblatex、TeX Gyre Termes 等）、Python 3 和 PyMuPDF（验证脚本）。清图额外需要 Pillow、OpenCV、NumPy。无本地 TeX 或字体时报告依赖，不用未经验证的转换代替。不要打包任何字体。

## 正文接口（优先显式环境）
```tex
\topic{一}{频谱搬移、叠加与截取}{频谱位置 · 带宽 · 增益}
\begin{problem}{7.6}{平方器实现幅度调制}{教材第345页}
完整原题文字与小问。
\sourcefigure[.65]{figs/p76.png}
\end{problem}
\begin{solution}
展开平方，分离目标项：
\begin{align*}
v(t)&=[x(t)+\cos\omega_0t]^2\\
&=x^2(t)+2x(t)\cos\omega_0t+\tfrac12+\tfrac12\cos2\omega_0t.
\end{align*}
% 后续公式、结果与图
\begin{remarkbox}{注}仅说明必要的条件。\end{remarkbox}
\end{solution}
\begin{methodbox}{方法归纳}
共性规律与最短推导。
\end{methodbox}
```
原书页码不适用时用自编标记；新版可将 `problem` 的来源栏写成“自编”并使用通用题号。`\partq{2}` 为小问标题。`\fig{p76.png}{.61}`、`\figpair{图名}{宽度比例}{图名}{宽度比例}`、`\plot{图名不带.pdf}{宽度比例}` 保留旧接口，默认 `figs/`。`\sourcefigure[.8]{figs/图名}` 可控制宽度，自动保持比例。对超长图可使用完整图的纵横比调节，不裁数学内容。

`\topic` 默认各专题另起页；短题允许连续排版。`solution` 框可自然跨页；不要把整章装入不可分页的 minipage。需要明确续解时在自然的小问分界另起 `solution`，或使用旧 `\contq`。旧稿中的 `\q`、`\sol`、`\solplain`、`\end{solutionbox}`、`\method`、`\route`、`\summaryblock` 等宏继续支持；新稿使用显式环境避免隐式开关错配。不得混用旧 `\sol` 与新 `solution` 开关。

## 视觉约束
- A4，18mm 左右边距，正文 10.5pt/14.4pt 行高；字体保留常规宋体。标题用字号区分，不加黑色粗体；数学 `\mathbf` 等保持原语义。
- 白底；浅灰题框 #D8DCE6，近白答框 #FDFEFF / #CCD9E3，浅米色提示 #FFFCF5 / #D8C79F，浅蓝灰方法 #F5F8FA / #B8CCD2。颜色仅辅助区分，不使用深色实底。题号与标签使用 #425C70。
- 连续公式链优先 `align*` / `aligned`，避免方框公式。图与解答相邻，文字不挤边。编译后完整检查页面。

## 来源和兼容性
固定样式来源于本项目最终的第七章浅框常规字重版；`elegantnote-local.cls` 保留作者、上游链接和 LPPL 1.3c 或更晚版本的声明，是本地兼容改版而非官方原版。`leftbar-theme.tex` 保留 latexzero 左边线设计来源与适配说明。链接： https://github.com/ElegantLaTeX/ElegantNote ； https://github.com/shunnli/latexzero 。无需每次重新搜索。不要将该模板说成出版社原版或商业讲义的精确复刻。
