\NeedsTeXFormat{LaTeX2e}[1998/12/01]
\ProvidesClass{bilets}[2010/06/07 Create documents containing tickets for the examinations]%Описание нашего класса
%Основан на классе article (с передачей опций ему)
%Заголовок согласно clsguide.pdf п. 3.1
\LoadClassWithOptions{extarticle}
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
%      \RequirePackage[utf8]{inputenc}

    %Поддержка русских переносов
  %    \RequirePackage[russian]{babel}
\RequirePackage{xltxtra}
\RequirePackage{xunicode}
\RequirePackage{fontspec}
\RequirePackage{polyglossia}
\setmainlanguage[babelshorthands=true,indentfirst=true]{russian}
\setotherlanguage{english}
%\setotherlanguage{english}


\defaultfontfeatures{Ligatures=TeX,Mapping=tex-text}


\setmainfont{Times New Roman}
\setromanfont{Times New Roman} 
\setsansfont{Arial} 
\setmonofont{Courier New}


\newfontfamily{\cyrillicfont}{Times New Roman} 
\newfontfamily{\cyrillicfontrm}{Times New Roman}
\newfontfamily{\cyrillicfonttt}{Courier New}
\newfontfamily{\cyrillicfontsf}{Arial}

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

\RequirePackage{stackengine}
\newcommand\xrowht[2][0]{\addstackgap[.5\dimexpr#2\relax]{\vphantom{#1}}}
%Создание нового окружения для описания билета Дополнительные %, чтобы не вставить в документ что-нибудь лишние.
\makeatletter
\newcommand{\@getnumbillet}[1]{%
\ifthenelse{\equal{#1}{}}{%
\addtocounter{@billetsnumber}{1}%
\arabic{@billetsnumber}%
}{#1}
}
\newcommand{\bilet}[4][]{%
{\centering
\noindent\begin{minipage}{0.99\textwidth}
\begin{tabular}{!{\vrule width 1.2pt}l!{\vrule width 1.2pt}>{\centering\arraybackslash}p{6cm}!{\vrule width 1.2pt}l!{\vrule width 1.2pt}}%
\Xhline{1.2pt}%
\multicolumn{3}{!{\vrule width 1.2pt}p{0.9\textwidth}!{\vrule width 1.2pt}}{\centering\@billetscollege}\\%
\Xhline{1.2pt}%
\multicolumn{1}{!{\vrule width 1.2pt}c!{\vrule width 1.2pt}}{РАССМОТРЕНО}&\textbf{Экзаменационный билет №\@getnumbillet{#1}}&
\multicolumn{1}{c!{\vrule width 1.2pt}}{УТВЕРЖДАЮ}\\
\hline
\multirow{4}{6cm}{%
предметной (цикловой) комиссией {\@billetscommision}
\newline
Протокол №1 от \@billetsprotocol
}%
&\@billetstypediscipline&\multirow{2}{5.5cm}{Заместитель директора по учебно-методической работе
}\\%
\hhline{~-~}%
&{\@billetsdiscipline}&\\
\hhline{~-~}%
&Специальность&\\
\hhline{~-~}%
&{\@billetsspec}&\\
\hline%
\multicolumn{1}{!{\vrule width 1.2pt}p{6cm}!{\vrule width 1.2pt}}{
Председатель ПЦК
}
&%
\begin{tabular}{>{\centering\arraybackslash}p{2.5cm}!{\vrule width 1.2pt}>{\centering\arraybackslash}p{2.5cm}}
Курс \@billetscourse
&Семестр \@billetssemestr
\end{tabular}
&%
\multicolumn{1}{p{6cm}!{\vrule width 1.2pt}}{
\underline{\hspace{3.5cm}} \@billetszamdir
}
\\%
\underline{\hspace{3.5cm}} \@billetspreds&
\begin{tabular}{>{\centering\arraybackslash}p{2.5cm}!{\vrule width 1.2pt}>{\centering\arraybackslash}p{2.5cm}}
&
\end{tabular}
&<<\underline{\hspace{1cm}}>> \underline{\hspace{3cm}} \@billetsyear г.\\
\Xhline{1.2pt}%
\multicolumn{3}{!{\vrule width 1.2pt}p{18cm}!{\vrule width 1.2pt}}{%
\begin{tabular}{p{16.5cm}|p{1,5cm}}
\textbf{1. Теоретический вопрос}

#2&\@billetstesteditemsi
\\[\biletsAdditionalTaskI]
\end{tabular}
}\\
\hline
\multicolumn{3}{!{\vrule width 1.2pt}p{18cm}!{\vrule width 1.2pt}}{%
\begin{tabular}{p{16.5cm}|p{1,5cm}}
\textbf{2. \@billetstypetaskii}

#3&
\@billetstesteditemsii
\\[\biletsAdditionalTaskII]
\end{tabular}
}\\\hline
\multicolumn{3}{!{\vrule width 1.2pt}p{18cm}!{\vrule width 1.2pt}}{%
\begin{tabular}{p{16.5cm}|p{1,5cm}}
\textbf{3. Практическое задание}

{#4}&\@billetstesteditemsiii
\\[\biletsAdditionalTaskIII]
\end{tabular}
}\\
\hline
\multicolumn{3}{!{\vrule width 1.2pt}p{18cm}!{\vrule width 1.2pt}}{%
{%
\begin{tabular}{p{5.5cm}|p{6cm}|p{7.5cm}}%
Преподаватель:&\underline{\hspace{5.5cm}}&\@billetsprof\\%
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
\newcommand{\@billetsprof}{Александров Р. В. }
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
\newcommand{\setTypeDiscipline}[1]{\renewcommand{\@billetstypediscipline}{#1}}
\newcommand{\@billetstypediscipline}{Дисциплина}
\newcommand{\setTypeTaskII}[1]{\renewcommand{\@billetstypetaskii}{#1}}
\newcommand{\@billetstypetaskii}{Практическое задание}
\newcommand{\setTestedItemsI}[1]{\renewcommand{\@billetstesteditemsi}{#1}}
\newcommand{\@billetstesteditemsi}{}
\newcommand{\setTestedItemsII}[1]{\renewcommand{\@billetstesteditemsii}{#1}}
\newcommand{\@billetstesteditemsii}{}
\newcommand{\setTestedItemsIII}[1]{\renewcommand{\@billetstesteditemsiii}{#1}}
\newcommand{\@billetstesteditemsiii}{}
\newcommand{\setProtocol}[1]{\renewcommand{\@billetsprotocol}{#1}}
\newcommand{\@billetsprotocol}{}
\newlength{\biletsAdditionalTaskI}
\newlength{\biletsAdditionalTaskII}
\newlength{\biletsAdditionalTaskIII}
\setlength{\biletsAdditionalTaskI}{4cm}
\setlength{\biletsAdditionalTaskII}{9cm}
\setlength{\biletsAdditionalTaskIII}{4cm}
\makeatother
\pagestyle{empty}
\voffset=-1in
\addtolength{\voffset}{5mm}
\hoffset=-1in
\addtolength{\hoffset}{10mm}
\topmargin=0cm
\headheight=-0mm%15mm
\headsep=0.5cm
\footskip=0.5cm
\textheight=\paperheight
\addtolength{\textheight}{0mm}
\oddsidemargin=0cm
\marginparsep=0cm
\marginparwidth=0cm
\textwidth=\paperwidth
\addtolength{\textwidth}{-10mm}
