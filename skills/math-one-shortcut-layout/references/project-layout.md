# 项目版式与接口

## 来源与分工
项目 `选填题快速解法研究/方法分类训练/`；原题版本 `33952c95cfc5cd725ddfddd06c62acb89fde4978`，研究输入 `e8b377ded9db3ed24f381278a9077f8b935d9ae8`。排版基础 `skills/exam-latex-layout/` 固定于 `d22250f0be667453141f4fc55b3e5fb44f318bab`。保留 ElegantNote 本地适配类（LPPL 1.3c 或更晚）与 latexzero 左线主题的原作者、来源及许可证声明。

原有十个任务继续按阶段状态与分配工作。extract 不写排版；build 只提供方法语义稿及 JSON，保留稳定题号、实际频次、简短用法、完整例题、独立练习和对应解析。review 检查数学和来源；最终协调者读取本 Skill 统一排版。不修改原卷、原批次和已核定内容；不因样式要求改变难度、条件、答案、公式、题量或统计。

## 版式规则
| 位置 | 处理 |
|---|---|
| 方法目录 | 普通三线表，方法名、确认次数、训练题量；不写虚构数据；正文不加封面广告语 |
| 方法标题 | 原浅灰蓝细框，宋体常规字重，编号和名字；小字频次 |
| 用法说明 | 原浅蓝灰左线方法框，简短，不强制多级标题 |
| 代表例题 | 白底浅灰细框；解答整体近白蓝灰框 |
| 分类练习 | 白底浅灰细框，连续编号、真实选项、题面；不提示答案 |
| 独立解析 | 另起页；近白蓝灰细框，题号和答案，公式对齐 |
| 必要提醒 | 原浅米色左线；没有实质内容则不使用 |
| 来源 | 末尾简短索引；题框末行显示简短定位，完整路径及改编说明列在索引 |

保留原模板的 A4、18mm、10.5pt/14.4pt 字号行距以及白底黑字；数学粗体有语义时保留。不得大面积彩块、公式单独套框、黑色加粗标题。目录可跨页，公式换行用 align*，图与对应题接近，答案另起页。仅调间距和环境，不能随意删内容。

## 接口
```tex
\TrainingPart{overview}{方法总览}
% 可用 tabularx / longtable 制作真实频次目录。
\MethodHeader{S01}{特殊值与特殊情形}{频次待统计}
\begin{methodbox}{何时用、怎么用}
短说明。
\end{methodbox}
\begin{trainingproblem}{S01-E}{代表例题}{来源/原创}
题意（不省略必要条件）。
\end{trainingproblem}
\begin{solution}
关键公式链及结论。
\end{solution}
\TrainingPart{practice}{分类强化训练}
\TrainingGroup{S01}{特殊值与特殊情形}
\begin{trainingproblem}{S01-01}{}{来源/改编/原创}
题面及选项。
\end{trainingproblem}
\TrainingPart{answers}{答案与简析}
\TrainingGroup{S01}{特殊值与特殊情形}
\begin{traininganswer}{S01-01}{答案}
独立可核验的快速推导。
\end{traininganswer}
\TrainingPart{sources}{来源索引}
% 题号、固定源文件、卷次/题号及处理说明；真实数据。
```
`TrainingPart` 的第一个参数为唯一 ASCII 书签 ID；`MethodHeader` 和 `TrainingGroup` 的方法 ID 与统计目录相同；`trainingproblem` 的题号在全文唯一、只用于题面书签；`traininganswer` 对应同号，答案书签采用不同前缀。原 `problem`、`solution`、`remarkbox`、`methodbox`、`sourcefigure` 仍可用。正式稿的 `content.tex` 由核定正文生成，不复制示例内容。

## 验收
- 题目、例题、答案数量及 ID 和 JSON 一致；确认统计、来源、题干、公式、答案与图像清单；原题定位可打开，原创不计入原题频次。
- 练习区无答案、提示和暗示方法的题目小标题；答案独立起页。方法介绍简洁；短题不额外强制分框总结。
- 使用原 build.py 两次独立构建；检查字体、公式和图形、缺字、超宽、断页、留白、目录及页眉、来源可读性。渲染逐页检查。报告真实数学与排版核验范围。
