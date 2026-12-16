TEOR=`sed 's/^/\\\\item /' teor.txt`
PRACTICE=`sed 's/^/\\\\item /' practice.txt`
echo "
\\\\documentclass{article}
\\\\usepackage[utf8]{inputenc}
\\\\usepackage[russian]{babel}
\\\\begin{document}
\\\\subsection*{Теоретические вопросы}
\\\\begin{enumerate}
$TEOR
\\\\end{enumerate}
\\\\subsection*{Практические задания}
\\\\begin{enumerate}
$PRACTICE
\\\\end{enumerate}
\\\\end{document}
"
