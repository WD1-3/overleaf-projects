# 解答范例（自编或教材型示例，非教材逐字原题）

## 短题：相位差不是频率差
题：同步解调第二载波为 $2\cos(\omega_0t+\theta)$；若高频项被滤去，求输出。

解：
\[
\begin{aligned}
v(t)&=2x(t)\cos\omega_0t\cos(\omega_0t+\theta)\\
&=x(t)\cos\theta+x(t)\cos(2\omega_0t+\theta),\\
\hat x(t)&=x(t)\cos\theta.
\end{aligned}
\]
不必再写三段“分析—方法—结果”。

## 综合题：离散调制（仅改变载波频率）
已知 $X(\Omega)$ 支撑于 $|\Omega|\le B$，先乘 $\cos(cn)$，再乘同一余弦，最后用低通恢复。

解：
\[
\begin{aligned}
v[n]&=x[n]\cos^2(cn)=\tfrac12x[n]+\tfrac12x[n]\cos(2cn),\\
V(\Omega)&=\tfrac12X(\Omega)+\tfrac14X(\Omega-2c)+\tfrac14X(\Omega+2c).
\end{aligned}
\]
离散频谱须按圆周判断距离。设 $0<c<\pi$，
\[
 d=\min_{k\in\mathbb Z}|2c-2k\pi|=2\min(c,\pi-c),\quad
 2B<d.
\]
故取 $B<\Omega_L<d-B$，低通增益为 $2$。

注：若 $c\to\pi$，搬移项回到基带附近；不能只用连续时间的 $c>B$。临界相接需另行说明边界谱线。

## 专题总结的写法
“频带分离”不是六个通信框图的六套公式。用支撑区间 $[c_i-B_i,c_i+B_i]$，从左右端点推出 $|c_1-c_2|>B_1+B_2$；离散频率把普通距离换成 $\min_k|c_1-c_2-2k\pi|$。对平方调制，平方项半宽变成 $2B$，目标半宽 $B$，因此 $c>3B$。把相关题号列在规律旁即可。

## 不合格写法
- “根据傅里叶变换的性质可以得到最终答案……”直接跳到恢复条件，省去搬移后频谱或交叉项。
- 为所有题填满“核心/本质/突破口/应试提醒/速记”栏目，每一栏重复已写公式。
- 仅罗列题号、关键词和最终公式，把它称为专题方法总结。
- 为满足一页而删掉原题小问、ROC、关键中间步骤或图。
