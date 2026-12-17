#!/usr/bin/env python3
"""Build the УКИТ materials browser inside the teaching repo.

Default mode (local): syncs vetted files from
~/nextcloud/files/organized_hand/МГКИТ/published into <repo>/mgkit/
(skipping anything that mentions student names), keeps CI-generated PDFs,
then regenerates index.html in every directory.

--index-only: regenerate index pages from the current mgkit/ tree without
copying (used by GitHub Actions after tex -> pdf compilation).

Index rules: only compiled output is published - PDFs replace .tex and
.docx sources, which are never listed. Build helpers (.cls/.sh/.py), images,
intermediate artifacts, dotfiles and \\input fragments are hidden.

Run:  python3 tools/build_mgkit_site.py [--index-only]
"""
import os, re, shutil, sys
from urllib.parse import quote

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.expanduser("~/nextcloud/files/organized_hand/МГКИТ/published")
DST = os.path.join(REPO, "mgkit")
MANIFEST = os.path.join(DST, ".build_manifest")

# --- files/dirs excluded from publication (student surnames & personal data) ---
EXCLUDE_DIRS = {
    "ПП-СР1-2014_2015",          # student coursework, surnames in filenames/content
}
EXCLUDE_FILES = {
    os.path.join("ОП", "2013", "for_parents.tex"),   # ФИО студента + оценки
    os.path.join("ОП", "2014", "parents.txt"),       # фамилии студентов + комментарии
}

# Технические исходники (.txt), содержимое которых уже опубликовано PDF-файлом
# того же каталога (скомпилированы из TeX-фрагментов / \item-списков). PDF —
# результат, исходники ничего не добавляют и засоряют указатели.
TECH_SOURCE_COVERED = {
    os.path.join("ОС", "bilets", "teor.txt"),
    os.path.join("ОС", "bilets", "questions.txt"),
    os.path.join("ОС", "bilets", "practice.txt"),
    os.path.join("ОСиС", "bilets", "teor.txt"),
    os.path.join("ОСиС", "bilets", "questions.txt"),
    os.path.join("ОСиС", "bilets", "practice.txt"),
    os.path.join("ОСиС", "bilets_206", "teor.txt"),
    os.path.join("ОСиС", "bilets_206", "questions.txt"),
    os.path.join("ОСиС", "bilets_206", "practice.txt"),
}

# extensions never listed on the pages (build helpers and Office sources —
# .docx/.doc are published as compiled PDFs by the CI, see compile_docx.py)
HIDDEN_EXT = {'.cls', '.sh', '.py', '.docx', '.doc'}
# never publish, never copy from source: spreadsheets with student grades
FORBIDDEN_EXT = {'.ods'}
# images and TeX intermediate artifacts are assets, not downloadable documents
IMAGE_EXT = {'.png', '.jpg', '.jpeg', '.gif', '.svg', '.bmp', '.webp', '.ico'}
ARTIFACT_EXT = {'.xdv', '.aux', '.log', '.out', '.toc', '.lof', '.lot',
                '.fls', '.fdb_latexmk', '.ps', '.dvi', '.gz', '.bbl', '.blg',
                '.idx', '.ilg', '.ind'}

COURSE_TITLES = {
    "ОП":        ("Основы программирования", "лекции, экзаменационные билеты, задачи, рабочие программы"),
    "ОС":        ("Операционные системы", "практические работы, контрольные, экзаменационные билеты"),
    "ОСиС":      ("ОСиС", "экзаменационные билеты и практика (специальность 09.02.07)"),
    "СП":        ("Прикладное и системное программирование", "теория, практика, ассемблер, билеты (вкл. 2021)"),
    "РМП":       ("Разработка мобильных приложений", "конспекты: архитектурные подходы, Gradle, Media, WorkManager"),
    "Квал":      ("Квалификационные экзамены", "шаблон и текст экзаменационных билетов"),
    "ЭОР":       ("Электронные образовательные ресурсы", "лекции, задачи и практики по курсам ОП, СП, РМП, МДК.05.02"),
    "about_pks": ("О специальностях", "презентации о специальностях ПКС (09.02.03) и ИСП (09.02.07)"),
    # новые разделы (перенос из to_published, декабрь 2026)
    "Ассемблер": ("Ассемблер", "задачник по ассемблеру"),
    "Введение в специальность": ("Введение в специальность", "презентации вводных лекций 2017–2018 годов"),
    "И-404": ("И-404", "методические рекомендации к курсовому проекту МДК.02.01"),
    "Инструментальные средства": ("Инструментальные средства", "сборники заданий и практические работы по годам (МДК.03.02)"),
    "Коррекционные курсы (Си)": ("Коррекционные курсы (Си)", "задачи по языку Си, октябрь–ноябрь 2013 года"),
    "Объектно-ориентированное программирование": ("Объектно-ориентированное программирование", "материалы к экзамену, сборник практических работ"),
    "Олимпиады": ("Олимпиады", "задачи олимпиад по основам программирования, 2009–2019"),
    "Портфолио": ("Портфолио", "о портфолио студента"),
    "Прикладное программирование": ("Прикладное программирование", "материалы по годам 2015–2019: курсовые, практики, экзамен"),
    "Программное обеспечение компьютерных сетей": ("Программное обеспечение компьютерных сетей", "рабочая программа, практики, самостоятельные работы, экзамен"),
    "Разработка кода": ("Разработка кода", "введение в предмет, лабораторные работы по git"),
    "Системное программирование": ("Системное программирование", "лекция по API операционных систем, контрольная и практические работы"),
    "Учебная практика (ПМ.01)": ("Учебная практика (ПМ.01)", "задания и календарно-тематические планы по годам"),
    "Учебная практика (ПМ.02)": ("Учебная практика (ПМ.02)", "задания и календарно-тематические планы по годам"),
    "Факультатив по C++ лохматых годов": ("Факультатив по C++ «лохматых годов»", "лекции и домашние задания по C++"),
}

# descriptive display names for nested folders (raw dir names are cryptic)
DIR_LABELS = {
    "ОП/2012": ("2012 год", "лекции, контрольные работы, экзаменационные билеты"),
    "ОП/2013": ("2013 год", "лекции, контрольные работы, задачи, МКР, экзаменационные билеты"),
    "ОП/2014": ("2014 год", "экзаменационные билеты, материалы экзамена, МКР"),
    "ОП/2015": ("2015 год", "письменные опросы (группа П-203)"),
    "ОП/2019": ("2019 год", "опросники, контрольная работа, письменные опросы"),
    "ОП/2022": ("2022 год", "сборник практических работ для ИСП (09.02.07)"),
    "ОП/2023": ("2023 год", "сборник практических работ для ИСП (09.02.07)"),
    "ОП/bilets": ("Программы к экзаменационным билетам", "трассировки на Паскале: массивы, списки, указатели"),
    "ОС/bilets": ("Билеты и вопросы к экзамену", "вопросы, практика, теория, шаблон билета"),
    "ОСиС/bilets": ("Билеты и вопросы к экзамену", "наборы вопросов к экзамену"),
    "ОСиС/bilets_206": ("Билеты и вопросы к экзамену (206)", "наборы вопросов 206 и 208"),
    "СП/2021 bilets": ("Билеты 2021 года", "экзаменационные билеты (304, 305), вопросы, практика, шаблоны"),
    "ЭОР/ОП": ("Основы программирования: лекции и задачи", "лекции 13, 18, 20–22; задачи 10–15"),
    "ЭОР/СП": ("Прикладное и системное программирование: задачи и самостоятельные работы", "задачи 1–6, темы, независимые работы, Flat Assembler"),
    "ЭОР/РМП": ("Разработка мобильных приложений: практические задания", "задачи 1–16"),
    "ЭОР/МДК.05.02": ("МДК.05.02", "лабораторные (UML-диаграммы, генерация кода), практические, задачи"),
    "ОП/2012/Лекции": ("Лекции", "лекции по основам программирования (PDF, тексты, программы)"),
    "ОП/2012/КР": ("Контрольные работы", "варианты контрольных работ 2012 года"),
    "ОП/2012/Экзамен": ("Экзаменационные билеты (2012)", "билеты и материалы экзамена 2012 года"),
    "ОП/2013/Лекции": ("Лекции", "методическое пособие по основам программирования, 2013 год"),
    "ОП/2013/КР": ("Контрольные работы", "варианты контрольных работ 2013 года"),
    "ОП/2013/МКР": ("Опросники", "опросники сентября–декабря 2013 года"),
    "ОП/2013/Экзамен": ("Экзаменационные билеты (2013)", "билеты экзамена 2013 года"),
    "ОП/2014/МКР": ("Опросник", "опросник ноября 2014 года"),
    "ОП/bilets/trace": ("Трассировки программ", "программы на Паскале для трассировки"),
    "ОП/bilets/trace/arrays": ("Массивы", "программы с массивами"),
    "ОП/bilets/trace/lists": ("Списки", "программы со списками"),
    "ОП/bilets/trace/pointers": ("Указатели", "программы с указателями"),
    # новые разделы и подпапки (перенос из to_published, декабрь 2026)
    "ОС/2018": ("2018 год", "опросники, теория и практика, материалы к экзамену"),
    "ОС/2019": ("2019 год", "практические работы, самостоятельные задания"),
    "ОС/2021": ("2021 год", "вопросы для подготовки к экзамену"),
    "ОП/2020": ("2020 год", "практические работы"),
    "Инструментальные средства/2015-2016 уч. год": ("2015–2016 уч. год", "вопросы и задания к зачету, практики, самостоятельные работы"),
    "Инструментальные средства/2016-2017 уч. год": ("2016–2017 уч. год", "сборник заданий для практических работ"),
    "Инструментальные средства/2020-2021 уч. год": ("2020–2021 уч. год", "сборник практических работ, вопросы к зачету"),
    "Прикладное программирование/2015 год": ("2015 год", "курсовой проект, практики, самостоятельные, экзамен"),
    "Прикладное программирование/2016 год": ("2016 год", "сборники заданий, презентации лекций, курсовой проект"),
    "Прикладное программирование/2017 год": ("2017 год", "практические работы, вопросы к экзамену"),
    "Прикладное программирование/2018": ("2018 год", "практические и самостоятельные работы"),
    "Прикладное программирование/2019": ("2019 год", "вопросы с кратким ответом"),
    "Учебная практика (ПМ.01)/2015 год": ("2015 год", "сборник заданий"),
    "Учебная практика (ПМ.01)/2016 год": ("2016 год", "сборник заданий"),
    "Учебная практика (ПМ.01)/2017 год": ("2017 год", "задание на практику, календарно-тематический план"),
    "Учебная практика (ПМ.01)/2019-2020 год": ("2019–2020 год", "задания, дневник практики"),
    "Учебная практика (ПМ.02)/2016": ("2016 год", "сборник практических заданий"),
    "Учебная практика (ПМ.02)/2017": ("2017 год", "задания, календарно-тематический план"),
}

# explicit, human-readable captions for files whose names are opaque
FILE_LABELS = {
    # корень сайта
    "Квал/bilets.pdf": "Билеты квалификационного экзамена",
    # ОП — уровень курса
    "ОП/exam.pdf": "Экзаменационные материалы (2018)",
    "ОП/ktp.pdf": "Календарно-тематический план",
    "ОП/problems.pdf": "Сборник практических работ (2015)",
    # ОП/2012 — контрольные работы
    "ОП/2012/КР/kr_input.pdf": "Контрольная работа №1",
    "ОП/2012/КР/kr2.pdf": "Контрольная работа №2",
    "ОП/2012/КР/kr2_double.pdf": "Контрольная работа №2 (правила оценивания)",
    "ОП/2012/КР/kr3.pdf": "Контрольная работа №3",
    "ОП/2012/КР/kr4.pdf": "Контрольная работа №4",
    "ОП/2012/КР/kr5.pdf": "Контрольная работа №5",
    "ОП/2012/КР/kr6.pdf": "Контрольная работа №6",
    "ОП/2012/КР/kr8.pdf": "Контрольная работа №8",
    "ОП/2012/КР/kr9.pdf": "Контрольная работа №9",
    "ОП/2012/КР/kr10.pdf": "Контрольная работа №10",
    # ОП/2012 — экзамен
    "ОП/2012/Экзамен/bilets.pdf": "Экзаменационные билеты (2012)",
    "ОП/2012/Экзамен/exam.pdf": "Экзаменационные материалы (2012)",
    # ОП/2012 — лекции
    "ОП/2012/Лекции/all.pdf": "Полный курс лекций",
    "ОП/2012/Лекции/lection2.pdf": "Лекция 2",
    "ОП/2012/Лекции/lection3-1.pdf": "Лекция 3",
    "ОП/2012/Лекции/lection4.pdf": "Лекция 4",
    "ОП/2012/Лекции/lection5.pdf": "Лекция 5",
    "ОП/2012/Лекции/lection 6.pdf": "Лекция 6",
    "ОП/2012/Лекции/lection 7.pdf": "Лекция 7 (дубль)",
    "ОП/2012/Лекции/lection 8.pdf": "Лекция 8 (дубль)",
    "ОП/2012/Лекции/lection 9.pdf": "Лекция 9 (дубль)",
    "ОП/2012/Лекции/lection 10.pdf": "Лекция 10",
    "ОП/2012/Лекции/lection 11.pdf": "Лекция 11",
    "ОП/2012/Лекции/ses.pas": "Пример: record с инициализатором",
    # ОП/2013
    "ОП/2013/attlist.pdf": "Аттестационный лист",
    "ОП/2013/attlist_2014.pdf": "Аттестационный лист (2014)",
    "ОП/2013/cicl.pdf": "Задачи для цикловой комиссии",
    "ОП/2013/ktp.pdf": "Календарно-тематический план",
    "ОП/2013/ktp_new.pdf": "Календарно-тематический план (обновлённый)",
    "ОП/2013/problems_for_mk_2013.pdf": "Сборник практических работ",
    "ОП/2013/Лекции/all.pdf": "Полный курс лекций",
    "ОП/2013/КР/kr7.pdf": "Контрольная работа №7",
    "ОП/2013/КР/kr9.pdf": "Контрольная работа №9",
    "ОП/2013/Экзамен/bilets.pdf": "Экзаменационные билеты (2013)",
    # ОП/2013 — опросники (МКР)
    "ОП/2013/МКР/20130909.pdf": "Опросник (9 сентября 2013)",
    "ОП/2013/МКР/20130911.pdf": "Опросник (11 сентября 2013)",
    "ОП/2013/МКР/20130916.pdf": "Опросник (16 сентября 2013)",
    "ОП/2013/МКР/20130918.pdf": "Опросник (18 сентября 2013)",
    "ОП/2013/МКР/20130922.pdf": "Опросник (22 сентября 2013)",
    "ОП/2013/МКР/20130929.pdf": "Опросник (29 сентября 2013)",
    "ОП/2013/МКР/20131002.pdf": "Опросник (2 октября 2013)",
    "ОП/2013/МКР/20131009.pdf": "Опросник (9 октября 2013)",
    "ОП/2013/МКР/20131014.pdf": "Опросник (14 октября 2013)",
    "ОП/2013/МКР/20131023.pdf": "Опросник (23 октября 2013)",
    "ОП/2013/МКР/20131028.pdf": "Опросник (28 октября 2013)",
    "ОП/2013/МКР/20131111.pdf": "Опросник (11 ноября 2013)",
    "ОП/2013/МКР/20131118.pdf": "Опросник (18 ноября 2013)",
    "ОП/2013/МКР/20131125.pdf": "Опросник (25 ноября 2013)",
    "ОП/2013/МКР/20131204.pdf": "Опросник (4 декабря 2013)",
    # ОП/2014
    "ОП/2014/МКР/20131105.pdf": "Опросник (5 ноября 2014)",
    "ОП/2014/bilets204_205.pdf": "Экзаменационные билеты (группы 204-205)",
    "ОП/2014/exam.pdf": "Экзаменационные материалы (2014)",
    "ОП/2014/exam204_205.pdf": "Экзаменационные материалы (группы 204-205)",
    "ОП/2014/ktp_new.pdf": "Календарно-тематический план (обновлённый)",
    # ОП/2015 — письменные опросы
    "ОП/2015/mkr1_2015_203.pdf": "Письменный опрос №1 (18.10.2015)",
    "ОП/2015/mkr2_2015_203.pdf": "Письменный опрос №2 (26.10.2015)",
    "ОП/2015/mkr3_2015_203.pdf": "Письменный опрос №3 (26.10.2015)",
    "ОП/2015/mkr4_2015_203.pdf": "Письменный опрос №4 (09.11.2015)",
    "ОП/2015/mkr5_2015_203.pdf": "Письменный опрос №5 (16.11.2015)",
    # ОП/2019
    "ОП/2019/20131002.pdf": "Опросник (2 декабря 2019)",
    "ОП/2019/20131009.pdf": "Опросник (5 декабря 2019)",
    "ОП/2019/kr_1_2.pdf": "Контрольная работа (осень 2019/2020)",
    "ОП/2019/mkr4_2015_203.pdf": "Письменный опрос (28.11.2019, П-203)",
    # ОП/2022, ОП/2023 — ИСП (разные редакции сборников)
    "ОП/2022/problems_for_isp.pdf": "Сборник практических работ для ИСП (09.02.07), 2022",
    "ОП/2023/problems_for_isp.pdf": "Сборник практических работ для ИСП (09.02.07), 2023",
    # ОП/bilets/trace — программы для трассировки
    "ОП/bilets/trace/arrays/1.pas": "Программа 1",
    "ОП/bilets/trace/arrays/2.pas": "Программа 2",
    "ОП/bilets/trace/arrays/3.pas": "Программа 3",
    "ОП/bilets/trace/arrays/4.pas": "Программа 4",
    "ОП/bilets/trace/arrays/5.pas": "Программа 5",
    "ОП/bilets/trace/arrays/6.pas": "Программа 6",
    "ОП/bilets/trace/arrays/7.pas": "Программа 7",
    "ОП/bilets/trace/arrays/11.pas": "Программа 11",
    "ОП/bilets/trace/arrays/12.pas": "Программа 12",
    "ОП/bilets/trace/arrays/13.pas": "Программа 13",
    "ОП/bilets/trace/arrays/14.pas": "Программа 14",
    "ОП/bilets/trace/lists/1.pas": "Программа 1 (списки)",
    "ОП/bilets/trace/pointers/5.pas": "Программа 5 (указатели)",
    # ОС
    "ОС/files.pdf": "Файловые системы и управление файлами",
    "ОС/mkr1_2019_20x.pdf": "Письменный опрос №1 (13.12.2018), вариант 1",
    "ОС/mkr1_2019_20x_1.pdf": "Письменный опрос №1 (13.12.2018), вариант 2",
    "ОС/mkr2_2019_20x.pdf": "Письменный опрос №2 (20.12.2018)",
    "ОС/mkr3_2019_20x.pdf": "Письменный опрос №3 (январь 2019), вариант 1",
    "ОС/mkr3_2019_20x_1.pdf": "Письменный опрос №3 (январь 2019), вариант 2",
    "ОС/practice9.pdf": "Практическая работа №9: классическая командная строка Windows",
    "ОС/practice10.pdf": "Практическая работа №10: современная командная строка Windows",
    "ОС/practice11.pdf": "Практическая работа №11: командная строка Linux",
    "ОС/practice9_11.pdf": "Замечание к практикам 9-11 (нумерация)",
    "ОС/practice_2021.pdf": "Практическая работа №1 (2021): установка Windows и командная строка",
    "ОС/bilets/questions.pdf": "Вопросы к экзамену",
    # ОСиС
    "ОСиС/bilets.pdf": "Экзаменационные билеты",
    "ОСиС/practice.txt": "Практика: обработка массива",
    "ОСиС/questions1.txt": "Вопросы: операционные системы и среды",
    "ОСиС/questions2.txt": "Вопросы: языки программирования",
    "ОСиС/bilets/questions.pdf": "Вопросы",
    "ОСиС/bilets/questions_208.pdf": "Вопросы (набор 208)",
    "ОСиС/bilets_206/questions.pdf": "Вопросы",
    "ОСиС/bilets_206/questions_206.pdf": "Вопросы (набор 206)",
    "ОСиС/bilets_206/questions_208.pdf": "Вопросы (набор 208)",
    # СП
    "СП/API_operatsionnykh_sistem.pdf": "Лекция: API операционных систем",
    "СП/Flat_assembler.pdf": "Лекция: Fasm (flat assembler)",
    "СП/Komandy_assemblera.pdf": "Лекция: команды ассемблера",
    "СП/Registry_segmenty_steki.pdf": "Лекция: ассемблер (реестр, сегменты стека)",
    "СП/Si.pdf": "Лекция: язык Си (системное программирование)",
    "СП/Vvedenie.pdf": "Лекция: введение в системное программирование",
    "СП/bilets_204.pdf": "Экзаменационные билеты (204)",
    "СП/bilets_205.pdf": "Экзаменационные билеты (205)",
    "СП/bilets_206.pdf": "Экзаменационные билеты (206)",
    "СП/practice.txt": "Практика",
    "СП/problems.pdf": "Задачи по программированию на Си",
    "СП/questions.pdf": "Теоретические вопросы",
    "СП/teor.txt": "Теория",
    "СП/2021 bilets/bilets_304.pdf": "Экзаменационные билеты (304)",
    "СП/2021 bilets/bilets_305.pdf": "Экзаменационные билеты (305)",
    "СП/2021 bilets/practice.txt": "Практика",
    "СП/2021 bilets/questions.pdf": "Теоретические вопросы",
    "СП/2021 bilets/teor.txt": "Теория",
    # РМП
    "РМП/architecture.pdf": "Архитектурные подходы",
    "РМП/gradle.pdf": "Gradle (система сборки)",
    "РМП/media.pdf": "Мультимедиа (Media)",
    "РМП/work_manager.pdf": "Work Manager (фоновые задачи)",
    # ЭОР/ОП
    "ЭОР/ОП/lection13.pdf": "Лекция 13: комбинированный тип (записи)",
    "ЭОР/ОП/lection18.pdf": "Лекция 18: файлы",
    "ЭОР/ОП/lection20.pdf": "Лекция 20: указатели и списки",
    "ЭОР/ОП/lection21.pdf": "Лекция 21: основы ООП",
    "ЭОР/ОП/lection22.pdf": "Лекция 22: тенденции развития программирования",
    "ЭОР/ОП/problem10.pdf": "Практическое задание 10: комбинированный тип",
    "ЭОР/ОП/problem11.pdf": "Практическое задание 11: типизированные файлы",
    "ЭОР/ОП/problem12.pdf": "Практическое задание 12: текстовые файлы",
    "ЭОР/ОП/problem13.pdf": "Практическое задание 13: бестиповые файлы",
    "ЭОР/ОП/problem14.pdf": "Практическое задание 14: списки",
    "ЭОР/ОП/problem15.pdf": "Практическое задание 15: объектно-ориентированное программирование",
    # ЭОР/СП
    "ЭОР/СП/Flat_assembler.pdf": "Справка по Fasm (flat assembler)",
    "ЭОР/СП/independents.pdf": "Самостоятельные работы",
    "ЭОР/СП/list.pdf": "Варианты заданий",
    "ЭОР/СП/problem1.pdf": "Практическое задание 1: программирование на языке Ассемблера",
    "ЭОР/СП/problem2.pdf": "Практическое задание 2: простые программы",
    "ЭОР/СП/problem3.pdf": "Практическое задание 3: строки",
    "ЭОР/СП/problem4.pdf": "Практическое задание 4: файлы",
    "ЭОР/СП/problem5.pdf": "Практическое задание 5: работа с файловой системой Linux",
    "ЭОР/СП/problem6.pdf": "Практическое задание 6: работа с файловой системой Windows",
    "ЭОР/СП/theme1.pdf": "Тема 1: введение в системное программирование",
    # ЭОР/РМП
    "ЭОР/РМП/problem1.pdf": "Практическое задание 1: основы языка Kotlin",
    "ЭОР/РМП/problem2.pdf": "Практическое задание 2: функции Kotlin",
    "ЭОР/РМП/problem3.pdf": "Практическое задание 3: функции высшего порядка",
    "ЭОР/РМП/problem4.pdf": "Практическое задание 4: регулярные выражения",
    "ЭОР/РМП/problem5.pdf": "Практическое задание 5: объектно-ориентированное программирование",
    "ЭОР/РМП/problem6.pdf": "Практическое задание 6: Dagger",
    "ЭОР/РМП/problem7.pdf": "Практическое задание 7: объектно-ориентированное программирование",
    "ЭОР/РМП/problem8.pdf": "Практическое задание 8: простейшие программы для Android",
    "ЭОР/РМП/problem9.pdf": "Практическое задание 9: автоматизация тестирования",
    "ЭОР/РМП/problem10.pdf": "Практическое задание 10: MVP",
    "ЭОР/РМП/problem11.pdf": "Практическое задание 11: RecyclerView",
    "ЭОР/РМП/problem12.pdf": "Практическое задание 12: MVVM",
    "ЭОР/РМП/problem13.pdf": "Практическое задание 13: вызов Activity других приложений",
    "ЭОР/РМП/problem14.pdf": "Практическое задание 14: простейшие программы",
    "ЭОР/РМП/problem15.pdf": "Практическое задание 15: вызов Activity других приложений",
    "ЭОР/РМП/problem16.pdf": "Практическое задание 16: простейшие программы",
    "ЭОР/РМП/problems.pdf": "Общие сведения по практическим заданиям (Kotlin)",
    # ЭОР/МДК.05.02
    "ЭОР/МДК.05.02/lr1.pdf": "Лабораторная 1: диаграммы вариантов использования и последовательности",
    "ЭОР/МДК.05.02/lr2.pdf": "Лабораторная 2: диаграммы кооперации и развёртывания, генерация кода",
    "ЭОР/МДК.05.02/lr3.pdf": "Лабораторная 3: диаграммы деятельности, состояния и классов, генерация кода",
    "ЭОР/МДК.05.02/lr4.pdf": "Лабораторная 4: диаграмма компонентов и генерация кода",
    "ЭОР/МДК.05.02/lr5.pdf": "Лабораторная 5: диаграмма потоков данных и генерация кода",
    "ЭОР/МДК.05.02/pr1.pdf": "Практическое занятие 1: GIT",
    "ЭОР/МДК.05.02/pr2.pdf": "Практическое занятие 2: Apache, MariaDB, PHP, Docker",
    "ЭОР/МДК.05.02/pr3.pdf": "Практическое занятие 3: объектно-ориентированное программирование в JavaScript",
    "ЭОР/МДК.05.02/pr4.pdf": "Практическое занятие 4: DOM и элементы управления",
    "ЭОР/МДК.05.02/problems.pdf": "Сборник задач и работ",
    # новые разделы (перенос из to_published, декабрь 2026)
    "elective_courses_2016.pdf": "Каталог факультативных курсов (2016)",
    "Ассемблер/Задачник.pdf": "Задачник по ассемблеру",
    "И-404/Курсовой проект МДК02.01.pdf": "Методические рекомендации к курсовому проекту (МДК.02.01)",
    "Инструментальные средства/2016-2017 уч. год/ii_problems.pdf": "Сборник заданий для практических работ (МДК.03.02, 2016)",
    "Коррекционные курсы (Си)/20131009.pdf": "Задачи по Си (9 октября 2013)",
    "Коррекционные курсы (Си)/20131010.pdf": "Задачи по Си (10 октября 2013)",
    "Коррекционные курсы (Си)/20131015.pdf": "Задачи по Си (15–16 октября 2013)",
    "Коррекционные курсы (Си)/20131023.pdf": "Задачи по Си (23 октября – 6 ноября 2013)",
    "ОС/2018/ОП.01.ПР.2018 new.pdf": "Сборник практических работ (ОП.01, 2018)",
    "Прикладное программирование/appl_prog_za4et_first_part_2014.pdf": "Вопросы для повторения к зачёту (МДК.01.02)",
    "Прикладное программирование/2016 год/appl_prog_independent_first_part.pdf": "Сборник заданий для самостоятельной работы (1 часть)",
    "Прикладное программирование/2016 год/appl_prog_practice_first_part.pdf": "Сборник заданий для практических работ (1 часть)",
    "Прикладное программирование/2016 год/present_1_1.pdf": "Презентация: цели и задачи дисциплины",
    "Прикладное программирование/2016 год/present_1_2.pdf": "Презентация: жизненный цикл программного обеспечения",
    "Прикладное программирование/2017 год/practice_appl_prog.pdf": "Практические работы (группа П-203)",
    "Программное обеспечение компьютерных сетей/exam.pdf": "Экзаменационные материалы (ПОКС)",
    "Программное обеспечение компьютерных сетей/program.pdf": "Рабочая программа дисциплины «ПОКС» (2012)",
    "Программное обеспечение компьютерных сетей/problems_for_mk.pdf": "Сборник практических работ (ПОКС)",
    "Программное обеспечение компьютерных сетей/sr_pr.pdf": "Самостоятельные и практические работы: создание сайта",
    "Программное обеспечение компьютерных сетей/pr2.pdf": "Практическая работа №2",
    "Программное обеспечение компьютерных сетей/pr3.pdf": "Практическая работа №3 (массивы, строки)",
    "Программное обеспечение компьютерных сетей/pr4.pdf": "Практические работы №4–5 (формы, динамические документы)",
    "Программное обеспечение компьютерных сетей/pr6.pdf": "Практическая работа №6 (функции)",
    "Программное обеспечение компьютерных сетей/pr7.pdf": "Практическая работа №7 (ООП)",
    "Программное обеспечение компьютерных сетей/pr8.pdf": "Практическая работа №8 (PHP, формы)",
    "Программное обеспечение компьютерных сетей/pr9.pdf": "Практическая работа №9 (PHP, БД)",
    "Программное обеспечение компьютерных сетей/pr10.pdf": "Практическая работа №10 (PHP, авторизация)",
    "Программное обеспечение компьютерных сетей/pr11.pdf": "Практическая работа №11 (PHP, Ajax)",
    "Разработка кода/Лабораторная работа _ git.pdf": "Лабораторная работа: git",
    "Системное программирование/lection_api.pdf": "Лекция: API операционных систем (2020)",
    "Факультатив по C++ лохматых годов/lection.pdf": "Лекция 1: язык C++",
    "Факультатив по C++ лохматых годов/lection_gos.pdf": "Лекция: параллельное программирование",
    "Факультатив по C++ лохматых годов/homework1.pdf": "Домашнее задание №1",
    "Факультатив по C++ лохматых годов/homework2.pdf": "Домашнее задание №2",
    "Факультатив по C++ лохматых годов/homework4.pdf": "Домашнее задание №4",
    "Факультатив по C++ лохматых годов/homework5.pdf": "Домашнее задание №5 (задание)",
    "Факультатив по C++ лохматых годов/homework5_solve.pdf": "Домашнее задание №5 (с пояснениями)",
    "Факультатив по C++ лохматых годов/tesis.pdf": "Тезисы: паттерны проектирования",
    "Учебная практика (ПМ.01)/2016 год/pm1_practice.pdf": "Сборник заданий для учебной практики (ПМ.01)",
    "Учебная практика (ПМ.02)/2016/УП.02.01 (v.6).pdf": "Сборник практических заданий для УП (ПМ.02)",
}


def dir_label(rel):
    """(name, desc) display label for a directory rel, or None."""
    rel = rel.replace(os.sep, "/")
    return DIR_LABELS.get(rel) or COURSE_TITLES.get(rel)

PAGE_TMPL = """<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<style>
:root {{ color-scheme: light dark }}
body {{ font-family: system-ui, -apple-system, "Segoe UI", Roboto, Arial; margin: 32px auto; max-width: 860px; padding: 0 16px; background: #fff; color: #111 }}
@media (prefers-color-scheme: dark) {{ body {{ background: #0b0b0b; color: #ddd }} }}
h1 {{ font-size: 1.3rem }}
.crumbs {{ font-size: .85rem; opacity: .7; margin-bottom: 14px }}
.crumbs a {{ color: inherit }}
ul {{ list-style: none; padding: 0 }}
li {{ margin: .35rem 0 }}
a {{ color: inherit; text-decoration: none; border-bottom: 1px solid rgba(128,128,128,.35) }}
a:hover {{ border-bottom-color: currentColor }}
.dir {{ font-weight: 600 }}
.size {{ font-size: .8rem; opacity: .6; margin-left: .5em }}
.src {{ font-size: .75rem; opacity: .55; margin-left: .6em }}
footer {{ margin-top: 28px; font-size: .8rem; opacity: .55 }}
</style>
</head>
<body>
<nav class="crumbs">{crumbs}</nav>
<h1>{title}</h1>
<ul>
{items}
</ul>
<footer>Материалы курсов УКИТ (МГУТУ им. К.Г. Разумовского).</footer>
</body>
</html>
"""


def excluded(rel):
    parts = rel.split(os.sep)
    if parts[0] in EXCLUDE_DIRS:
        return True
    if rel in EXCLUDE_FILES or rel in TECH_SOURCE_COVERED:
        return True
    # .cpt are bare "\input{...}" stubs (ticket assembly helpers) - never published
    if os.path.splitext(rel)[1].lower() == '.cpt':
        return True
    # .ods spreadsheets hold student grades - never published, never synced
    if os.path.splitext(rel)[1].lower() in FORBIDDEN_EXT:
        return True
    # _-prefixed files/dirs are stripped by Jekyll on GitHub Pages (404 there);
    # they are legacy drafts (_p/_q1/_q2.txt duplicates), never published
    return any(p.startswith('_') for p in parts)


def visible_file(d, fn):
    """Whether a file in directory d should be listed."""
    if fn.startswith('.') or fn.startswith('_') or fn == 'index.html':
        return False
    if fn.startswith('template'):
        return False  # internal stubs (template.tex / template_common.pdf)
    rel = os.path.relpath(os.path.join(d, fn), DST)
    if excluded(rel):
        return False  # excluded by name (grades, student data, covered tech sources)
    ext = os.path.splitext(fn)[1].lower()
    if ext in HIDDEN_EXT or ext in IMAGE_EXT or ext in ARTIFACT_EXT:
        return False
    if ext == '.tex':
        # sources are never published directly - only their compiled PDFs
        return False
    return True


def _balanced_brace(text, open_idx):
    """open_idx points at '{'; return the balanced inner content or None."""
    depth = 0
    start = None
    i = open_idx
    n = len(text)
    while i < n:
        c = text[i]
        if c == '\\':
            i += 2
            continue
        if c == '{':
            depth += 1
            if depth == 1:
                start = i + 1
        elif c == '}':
            depth -= 1
            if depth == 0:
                return text[start:i]
        i += 1
    return None


def _clean_title(t):
    t = re.sub(r'\\{2,}', ' ', t)            # \\ / \\\\ line breaks -> space
    t = re.sub(r'\\[a-zA-Z@]+\*?', ' ', t)   # \command -> space
    t = re.sub(r'\\([^a-zA-Z])', r'\1', t)   # \& \$ \_ -> bare character
    t = t.replace('{', '').replace('}', '')
    return re.sub(r'\s+', ' ', t).strip()


def extract_title(path):
    """Meaningful document name from \\title or \\setDiscipline, or None."""
    try:
        with open(path, encoding='utf-8', errors='replace') as fh:
            text = fh.read()
    except OSError:
        return None
    for pat in (r'\\title\s*(?:\[[^\]]*\])?\s*\{', r'\\setDiscipline\s*\{'):
        m = re.search(pat, text)
        if m:
            inner = _balanced_brace(text, m.end() - 1)
            if inner:
                cleaned = _clean_title(inner)
                if cleaned:
                    return cleaned
    return None


def year_of(name):
    """Last 20xx year appearing in a file/dir name, else None."""
    m = re.findall(r'20\d{2}', name)
    return int(m[-1]) if m else None


def base_label(root, fn, rel="."):
    """Human-friendly link text: explicit label, doc title (+ year), or cleaned name."""
    key = f"{rel}/{fn}".replace(os.sep, "/") if rel not in (".", "") else fn.replace(os.sep, "/")
    if key in FILE_LABELS:
        return FILE_LABELS[key]
    base, ext = os.path.splitext(fn)
    if ext.lower() in ('.tex', '.pdf'):
        tex_path = os.path.join(root, base + '.tex')
        if os.path.exists(tex_path):
            title = extract_title(tex_path)
            if title:
                y = year_of(base)
                if y and str(y) not in title:
                    return f"{title} ({y})"
                return title
    return base.replace('_', ' ')


def _sort_key(name):
    """Newest-first: dated items by year desc, then undated by name."""
    y = year_of(name)
    return (0 if y else 1, -(y or 0), name.lower())


def human_size(n):
    for unit in ("Б", "КБ", "МБ", "ГБ"):
        if n < 1024 or unit == "ГБ":
            return f"{n:.0f} {unit}" if unit == "Б" else f"{n:.0f} {unit}"
        n /= 1024.0


def file_sha(path):
    import hashlib
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(65536), b''):
            h.update(chunk)
    return h.hexdigest()


def transcode_utf8(path):
    """Rewrite legacy 8-bit text files (cp1251/cp866/koi8-r) as UTF-8: browsers
    default to UTF-8, so cp1251 sources render as mojibake otherwise."""
    try:
        data = open(path, 'rb').read()
    except OSError:
        return
    try:
        data.decode('utf-8')
        return  # already utf-8
    except UnicodeDecodeError:
        pass
    for enc in ('cp1251', 'cp866', 'koi8-r', 'iso8859-5'):
        try:
            text = data.decode(enc)
        except UnicodeDecodeError:
            continue
        with open(path, 'w', encoding='utf-8', newline='') as f:
            f.write(text)
        print(f'  transcoded to utf-8: {os.path.relpath(path, DST)} (was {enc})')
        return


def sync():
    """Copy vetted sources from Nextcloud, keeping generated PDFs/indexes."""
    if not os.path.isdir(SRC):
        sys.exit(f"source not found: {SRC}")
    src_files = {}
    for root, dirs, files in os.walk(SRC):
        dirs.sort()
        rel_root = os.path.relpath(root, SRC)
        dirs[:] = [d for d in dirs if not excluded(
            d if rel_root == "." else os.path.join(rel_root, d))]
        for fn in files:
            rel = fn if rel_root == "." else os.path.join(rel_root, fn)
            if not excluded(rel):
                src_files[rel] = file_sha(os.path.join(SRC, rel))
    old = {}
    if os.path.exists(MANIFEST):
        for line in open(MANIFEST, encoding='utf-8').read().splitlines():
            if line.strip():
                sha_, _, rel = line.partition('  ')
                old[rel] = sha_
    os.makedirs(DST, exist_ok=True)
    copied = removed = 0
    for rel in sorted(src_files):
        d = os.path.dirname(os.path.join(DST, rel))
        os.makedirs(d, exist_ok=True)
        dst_p = os.path.join(DST, rel)
        if not os.path.exists(dst_p):
            copied += 1
        shutil.copy2(os.path.join(SRC, rel), dst_p)
        if rel.lower().endswith(('.txt', '.pas')):
            transcode_utf8(dst_p)
        # tex content changed -> drop stale CI-generated PDF so it recompiles
        if (rel.endswith('.tex') and old.get(rel) != src_files[rel]):
            gen_pdf = dst_p[:-4] + '.pdf'
            if rel[:-4] + '.pdf' not in src_files and os.path.exists(gen_pdf):
                os.remove(gen_pdf)
    for rel in sorted(set(old) - set(src_files)):
        p = os.path.join(DST, rel)
        if os.path.exists(p):
            os.remove(p)
            removed += 1
            if rel.endswith('.tex'):
                gen_pdf = os.path.join(DST, rel[:-4] + '.pdf')
                if rel[:-4] + '.pdf' not in src_files and os.path.exists(gen_pdf):
                    os.remove(gen_pdf)
                    removed += 1
            d = os.path.dirname(p)
            while d != DST and not os.listdir(d):
                os.rmdir(d)
                d = os.path.dirname(d)
    with open(MANIFEST, 'w', encoding='utf-8') as f:
        for rel in sorted(src_files):
            f.write(f"{src_files[rel]}  {rel}\n")
    print(f"synced {len(src_files)} files from source (new: {copied}, stale removed: {removed})")


def write_indexes():
    # bottom-up: does a directory hold anything worth linking to?
    _hc = {}

    def has_content(d):
        if d in _hc:
            return _hc[d]
        _hc[d] = False
        try:
            entries = os.listdir(d)
        except OSError:
            return False
        res = False
        for e in entries:
            p = os.path.join(d, e)
            if os.path.isdir(p):
                if not e.startswith('.') and has_content(p):
                    res = True
                    break
            elif visible_file(d, e):
                res = True
                break
        _hc[d] = res
        return res

    n = 0
    pruned = 0
    for root, dirs, files in os.walk(DST):
        dirs.sort()
        dirs[:] = [d for d in dirs if not d.startswith('.')]
        rel = os.path.relpath(root, DST)
        # a directory with nothing visible to list is not part of the site
        if rel != "." and not has_content(root):
            stale = os.path.join(root, "index.html")
            if os.path.exists(stale):
                os.remove(stale)
                pruned += 1
            continue
        parts = [] if rel == "." else rel.split(os.sep)
        depth = len(parts)
        up = "../" * depth
        crumbs = []
        if depth:
            crumbs.append(f'<a href="{up}index.html">УКИТ</a>')
            for i, part in enumerate(parts):
                lab = dir_label(os.sep.join(parts[:i + 1]))
                label = lab[0] if lab else part
                if i == depth - 1:
                    crumbs.append(label)  # current page: plain text, not a self-link
                else:
                    # climbing depth-i-1 levels from the page dir already lands on
                    # this crumb's own directory; appending the part name doubled
                    # the segment (ОП/ОП/index.html -> 404)
                    href = "../" * (depth - i - 1) + "index.html"
                    crumbs.append(f'<a href="{href}">{label}</a>')
        items = []
        # file links: direct files + the single file of a one-file folder
        # (a folder holding exactly one file is shown as that file itself)
        links = []  # (href, label, size, fname)
        vis = sorted((f for f in files if visible_file(root, f)), key=_sort_key)
        for f in vis:
            links.append((quote(f), base_label(root, f, rel),
                          human_size(os.path.getsize(os.path.join(root, f))), f))
        for d in sorted(dirs, key=_sort_key):
            dpath = os.path.join(root, d)
            if not has_content(dpath):
                continue
            d_vis = [f for f in os.listdir(dpath) if visible_file(dpath, f)]
            d_subs = [s for s in os.listdir(dpath)
                      if not s.startswith('.')
                      and os.path.isdir(os.path.join(dpath, s))
                      and has_content(os.path.join(dpath, s))]
            if len(d_vis) == 1 and not d_subs:
                fn = d_vis[0]
                rel_sub = os.path.join(rel, d) if rel != "." else d
                links.append((f"{quote(d)}/{quote(fn)}", base_label(dpath, fn, rel_sub),
                              human_size(os.path.getsize(os.path.join(dpath, fn))), fn))
                continue
            lab = dir_label(os.path.join(rel, d) if rel != "." else d)
            if lab:
                name, desc = lab
                items.append(f'<li><a class="dir" href="{quote(d)}/index.html">📁 {name}</a>'
                             f'<span class="size">{desc}</span></li>')
            else:
                items.append(f'<li><a class="dir" href="{quote(d)}/index.html">📁 {d}/</a></li>')
        counts = {}
        for _, lab, _, _ in links:
            counts[lab] = counts.get(lab, 0) + 1
        for href, lab, size, fn in links:
            if counts[lab] > 1:  # same title twice -> append a distinguishing token
                stem, ext = os.path.splitext(fn)
                nums = re.findall(r'\d+', stem)
                if nums and not any(n in lab for n in nums):
                    lab = f"{lab} {nums[-1]}"
                else:
                    lab = f"{lab} ({ext.lstrip('.')})"
            items.append(f'<li><a href="{href}">{lab}</a>'
                         f'<span class="size">{size}</span></li>')
        if rel == ".":
            title = "УКИТ — материалы курсов"
        else:
            lab = dir_label(rel)
            title = lab[0] if lab else rel.replace(os.sep, " / ")
        html = PAGE_TMPL.format(title=title, crumbs=" → ".join(crumbs), items="\n".join(items))
        with open(os.path.join(root, "index.html"), "w", encoding="utf-8") as fh:
            fh.write(html)
        n += 1
    print(f"generated {n} index pages, pruned {pruned} empty dirs -> {DST}")


def main():
    index_only = "--index-only" in sys.argv
    if not index_only:
        sync()
    write_indexes()


if __name__ == "__main__":
    main()