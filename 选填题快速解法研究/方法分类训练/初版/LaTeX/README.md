# 初版 XeLaTeX 工程

固定基础模板、项目封装和原编译脚本均按已核实的 Git blob 原样复制。主文件 main.tex，使用 XeLaTeX；完整源码与 content.tex 同目录。本地验收：`python build.py . --output ../数学一快速解法分类训练.pdf --repeat 2 --report ../编译报告.json`。编译后逐页检查，不将依赖烟雾测试当成全稿验收。
