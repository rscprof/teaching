\NeedsTeXFormat{LaTeX2e}[1998/12/01]
\ProvidesClass{bilets}[2010/06/07 Create documents containing tickets for the examinations]%Описание нашего класса
%Основан на классе article (с передачей опций ему)
%Заголовок согласно clsguide.pdf п. 3.1
\LoadClassWithOptions{article}
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
%%                     Класс, предназначенный для оформления экзаменационных билетов колледжа                   %%
%% Команды:                                                                                                     %%
%% \bilet{<содержание билета}           генерирует билет с последовательно увеличивающимися номерами            %%
%% \bilet[<номер>]{<содержание билета>} генерирует билет с данным номером                                       %%
%% \setCollege{<название колледжа>}     устанавливает название колледжа (по умолчанию ГОУ СПО МГКИТ)            %%
%% \setCommission{<название коммиссии>} устанавливает название цикловой коммиссии (по умолчанию информатики,    %%
%%					программирования и программных средств)                                 %%
%% \zamDir{<Фамилия И. О.>}             устанавливает ФИО зам. директора по УВР (по умолчанию Кумскова И. А.)   %%
%% \setDiscipline{<Дисциплина>}         устанавливает название предмета (по умолчанию пусто)                    %%
%% \setProf{<Преподаватель>}		устанавливает ФИО преподавателя (по умолчанию А. И. Глускер)           	%%
%% \setPreds{<Председатель>}		устанавливает ФИО председателя цикловой коммиссии (по умолчанию 	%%
%%												Т. В. Доррер)   %%
%% \setYear{<Номер года>}		устанавливает номер года (по умолчанию текущий)				%%
%% \setSemestr{<Номер семестра>}	устанавливает номер семестра (по умолчанию пусто)			%%
%% \setCourse{<Номер курса>}		устанавливает номер курса (по умолчанию пусто)				%%
%% \setSpec{<Номер специальности>}	устанавливает номер специальности (по умолчанию пусто)			%%
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
%Требуемые пакеты
  %Поддержка русского языка
    %Кодировка
      \RequirePackage[utf8]{inputenc}
    %Поддержка русских переносов
      \RequirePackage[russian]{babel}
  %Поддержка в таблицах объединения ячеек по вертикали
    \RequirePackage{multirow}
  %Поддержка дополнительных способов рисования границ ячеек и таблиц
    \RequirePackage{hhline}
  %Устранение лишних полей
  %  \RequirePackage{fullpage}
  %Поддержка жирных линий в таблицах
    \RequirePackage{makecell}
  %Для поддержки команд сравнения
    \RequirePackage{ifthen}
  %Для вывода года
%    \RequirePackage{datetime}
%Создание нового окружения для описания билета Дополнительные %, чтобы не вставить в документ что-нибудь лишние.
\makeatletter
\newcommand{\@getnumbillet}[1]{%
\ifthenelse{\equal{#1}{}}{%
\addtocounter{@billetsnumber}{1}%
\arabic{@billetsnumber}%
}{#1}
}
\newcommand{\bilet}[2][]{%
{\centering
\noindent\begin{minipage}{0.95\textwidth}
\begin{tabular}{!{\vrule width 1.2pt}l|l|l!{\vrule width 1.2pt}}%
\Xhline{1.2pt}%
\multicolumn{3}{!{\vrule width 1.2pt}p{0.9\textwidth}!{\vrule width 1.2pt}}{\centering\@billetscollege}\\%
\hline%
\multicolumn{1}{!{\vrule width 1.2pt}c|}{УТВЕРЖДАЮ}&\textbf{Экзаменационный билет №\@getnumbillet{#1}}&\multirow{2}{5cm}{%
Рассмотрено предметной (цикловой) комиссией {\small \@billetscommision}}%
\\%
\hhline{--~}%
\multicolumn{1}{!{\vrule width 1.2pt}p{5cm}|}{%
Зам. директора по УМР

\vspace{0.5cm}%
\hfill \@billetszamdir}%
&\multicolumn{1}{p{5cm}|}{%
Комплексный экзамен по 

\textbf{\@billetsdiscipline}}&\\%
\hline%
&Специальность: \@billetsspec&<<31>> августа \@billetsyear{} г.\\%
\hline%
<<\hspace{0.5cm}>> \hspace{2cm} \@billetsyear г.&Курс \@billetscourse\quad Семестр \@billetssemestr&Протокол №1\\%
\Xhline{1.2pt}%
\multicolumn{3}{!{\vrule width 1.2pt}p{15cm}!{\vrule width 1.2pt}}{%
#2
{%
\hfill%
\begin{tabular}{lp{2cm}l}%
Преподаватель:&&\@billetsprof\\%
Преподаватель:&&\@billetstwoprof\\%
Председатель цикловой комиссии:&&\@billetspreds\\%
\end{tabular}%

}%
}\\%
\Xhline{1.2pt}%
\end{tabular}%
\end{minipage}\\[20pt]}
}
% \renewcommand{\bilet}[2][]{%
% {
% \centering
% \noindent\begin{minipage}{0.95\textwidth}
% 
% \centering\Large\bfseries Подготовка к экзамену
% 
% \normalsizeВариант №\@getnumbillet{#1}
% 
% \normalfont\normalsize
% #2
% 
% \end{minipage}\\[20pt]}
% }
\makeatother
%Команда установление названия колледжа
\makeatletter
\newcommand{\setCollege}[1]{\renewcommand{\@billetscollege}{#1}}
\newcommand{\@billetscollege}{ ФГБОУ ВО <<МГУТУ им. К. Г. Разумовского (ПКУ)>>

Университетский колледж информационных технологий}
%Название комиссии
\newcommand{\setCommision}[1]{\renewcommand{\@billetscommision}{#1}}
\newcommand{\@billetscommision}{информатики, программирования и программных средств}
%Номера билетов
\newcounter{@billetsnumber}
\setcounter{@billetsnumber}{0}
%Заместитель директора по УВР
\newcommand{\zamDir}[1]{\renewcommand{\@billetszamdir}{#1}}
\newcommand{\@billetszamdir}{И. А. Кумскова}
%Название дисциплины
\newcommand{\setDiscipline}[1]{\renewcommand{\@billetsdiscipline}{#1}}
\newcommand{\@billetsdiscipline}{}
\newcommand{\setProf}[1]{\renewcommand{\@billetsprof}{#1}}
\newcommand{\@billetsprof}{Глускер А. И. }
\newcommand{\setPreds}[1]{\renewcommand{\@billetspreds}{#1}}
\newcommand{\@billetspreds}{}
\newcommand{\setYear}[1]{\renewcommand{\@billetsyear}{#1}}
\newcommand{\@billetsyear}{\number\year}
\newcommand{\setSemestr}[1]{\renewcommand{\@billetssemestr}{#1}}
\newcommand{\@billetssemestr}{}
\newcommand{\setCourse}[1]{\renewcommand{\@billetscourse}{#1}}
\newcommand{\@billetscourse}{}
\newcommand{\setSpec}[1]{\renewcommand{\@billetsspec}{#1}}
\newcommand{\@billetsspec}{}
\newcommand{\setProfTwo}[1]{\newcommand{\@billetstwoprof}{#1}}
\makeatother
\pagestyle{empty}
\voffset=-1in
\addtolength{\voffset}{5mm}
\hoffset=-1in
\addtolength{\hoffset}{10mm}
\topmargin=0cm
\headheight=15mm
\headsep=0.5cm
\footskip=0.5cm
\textheight=\paperheight
\addtolength{\textheight}{-40mm}
\oddsidemargin=0cm
\marginparsep=0cm
\marginparwidth=0cm
\textwidth=\paperwidth
\addtolength{\textwidth}{-30mm}
