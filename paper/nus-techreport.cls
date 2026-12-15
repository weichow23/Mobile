\NeedsTeXFormat{LaTeX2e}
\ProvidesClass{nus-techreport}[2026/10/11 v1.0 Reusable NUS-themed technical report]

\newif\ifnr@numbers
\DeclareOption{numbers}{\nr@numberstrue}
\DeclareOption{authoryear}{\nr@numbersfalse}
\DeclareOption*{\PassOptionsToClass{\CurrentOption}{article}}
\ProcessOptions\relax
\LoadClass{article}
\RequirePackage[top=2.25cm,bottom=2.5cm,left=2.5cm,right=2.5cm,columnsep=0.65cm]{geometry}
\RequirePackage{microtype,parskip,hyphenat,etoolbox}
\RequirePackage[english]{babel}
\RequirePackage{fix-cm}
\RequirePackage[T1]{fontenc}
\DisableLigatures[f]{family=sf*}
\renewcommand*\ttdefault{cmvtt}
\providecommand\reportfontpath{assets/fonts}
\DeclareFontFamily{T1}{optimistic}{}
\DeclareFontShape{T1}{optimistic}{m}{n}{<-> s * [0.88] \reportfontpath/optimistic}{}
\DeclareFontShape{T1}{optimistic}{b}{n}{<-> s * [0.88] \reportfontpath/optimistic}{}
\ifdefined\pdfmapline
  \pdfmapline{+optimistic < \reportfontpath/Optimistic.ttf <T1-WGL4.enc}
\else
  \ClassError{nus-techreport}{Use pdfLaTeX for the bundled report fonts}{Select pdfLaTeX as the compiler.}
\fi
\renewcommand{\sfdefault}{optimistic}
\DeclareTextFontCommand{\textbf}{\bfseries\sffamily}
\ifnr@numbers
  \RequirePackage[numbers,square]{natbib}
\else
  \RequirePackage[round,authoryear]{natbib}
\fi
\def\bibfont{\small}
\RequirePackage{nus-techreport}

\newcommand\nr@title{}
\newcommand\nr@subtitle{}
\newcommand\nr@authors{}
\newcommand\nr@pdfauthors{}
\newcommand\nr@affiliations{}
\newcommand\nr@roles{}
\newcommand\nr@metadata{}
\newcommand\nr@abstract{}
\renewcommand{\title}[1]{\gdef\nr@title{#1}}
\newcommand{\reportsubtitle}[1]{\gdef\nr@subtitle{#1}}
\DeclareRobustCommand{\nr@authormark}[1]{%
  \hspace{0.06em}%
  \raisebox{0.55ex}{{\fontsize{\nr@authormarksize}{\nr@authormarksize}\selectfont
    \ensuremath{#1}}}}
\newcommand\nr@authorformat[2]{{\sffamily\bfseries #2\ifstrempty{#1}{}{\nr@authormark{#1}}}}
\newcommand\reportauthor[2][]{%
  \ifdefempty{\nr@authors}{}{\gappto\nr@authors{, }}%
  \gappto\nr@authors{\nr@authorformat{#1}{#2}}%
  \ifdefempty{\nr@pdfauthors}{}{\gappto\nr@pdfauthors{, }}%
  \gappto\nr@pdfauthors{#2}}
\renewcommand\author[2][]{\reportauthor[#1]{#2}}
\newcommand\reportaffiliation[2][]{%
  \ifdefempty{\nr@affiliations}{}{\gappto\nr@affiliations{, }}%
  \gappto\nr@affiliations{{\normalsize\ifstrempty{#1}{}{\textsuperscript{#1}}#2}}}
\newcommand\reportrole[2][]{%
  \ifdefempty{\nr@roles}{}{\gappto\nr@roles{, }}%
  \gappto\nr@roles{{\small\ifstrempty{#1}{}{\ensuremath{#1}\hspace{0.35em}}#2}}}
\newcommand\reportmetadata[2][]{%
  \ifstrempty{#2}{}{%
    \ifdefempty{\nr@metadata}{}{\gappto\nr@metadata{\par}}%
    \gappto\nr@metadata{{\small\ifstrempty{#1}{}{{\sffamily\bfseries #1:} }#2}}}}
\renewcommand\date[1]{\reportmetadata[Date]{#1}}
\renewcommand\abstract[1]{\gdef\nr@abstract{#1}}
\AtBeginDocument{\hypersetup{pdftitle={\nr@title},pdfauthor={\nr@pdfauthors}}}

\newcommand\ps@nusreport{%
  \def\@oddfoot{\hfil{\sffamily\bfseries
    \fontsize{\nr@pagesize}{\nr@pageleading}\selectfont\color{reportAccent}\thepage}}%
  \let\@evenfoot\@oddfoot
  \let\@oddhead\@empty
  \let\@evenhead\@empty}
\pagestyle{nusreport}

\newcommand\nr@titlefont{\sffamily\bfseries
  \fontsize{\nr@titlesize}{\nr@titleleading}\selectfont\color{reportAccent}}
\newcommand\nr@maketitle{%
  \par\begingroup
    \setlength{\parindent}{0pt}\setlength{\parskip}{0pt}%
    \raggedright\nohyphens
    {\color{reportAccent}\rule{\linewidth}{1pt}\par}%
    \vspace{9pt}{\nr@titlefont\nr@title\par}%
    \ifdefempty{\nr@subtitle}{}{\vspace{2pt}{\nr@titlefont\nr@subtitle\par}}%
    \ifdefempty{\nr@authors}{}{\vspace{16pt}{%
      \fontsize{\nr@authorsize}{\nr@authorleading}\selectfont\nr@authors\par}}%
    \ifdefempty{\nr@affiliations}{}{\vspace{12pt}\nr@affiliations\par}%
    \ifdefempty{\nr@resources}{}{\vspace{12pt}\reportresources\par}%
    \ifdefempty{\nr@roles}{}{\vspace{8pt}\nr@roles\par}%
    \ifdefempty{\nr@metadata}{}{\vspace{9pt}{\color{reportInk}\nr@metadata\par}}%
  \endgroup\par\vspace{8pt}}
\renewcommand\maketitle{%
  \if@twocolumn\twocolumn[\nr@maketitle]\else\nr@maketitle\fi
  \ifnr@hidefirst\thispagestyle{empty}\fi}
\newcommand\reportabstract{%
  \begingroup
  \ifnr@abstractbreakable\tcbset{nrAbstract/.append style={breakable}}\fi
  \begin{tcolorbox}[nrAbstract,width=\linewidth]
    {\sffamily\bfseries\fontsize{\nr@abstractsize}{\nr@abstractleading}\selectfont Abstract\par}%
    \vspace{1.2ex}\setlength{\parindent}{0pt}\setlength{\parskip}{0.4ex}%
    \nr@abstract\par
  \end{tcolorbox}
  \endgroup}
\endinput
