%        1         2         3         4         5         6         7         8         9         0         1         2
%23456789012345678901234567890123456789012345678901234567890123456789012345678901234567890123456789012345678901234567890

% Si los comandos pueden ser usados en cualquier clase de documento, entonces se debe hacer un paquete, de lo contrario se hace una clase.

%% Identificacion
%% ----------------

% Indicar que se necesita la version de LaTex2e
\NeedsTeXFormat{LaTeX2e}[1994/06/01]
% Indicar cual es el paquete que se esta creando
\ProvidesClass{article-unal}[2019/11/14 v1.0 Clase para los documentos de la Universidad Nacional de Colombia]


%% Declaraciones preliminares
%% ----------------------------

% Obtiene los parámetros con que se invocan en la clase y los pasa a la clase
\DeclareOption*{\PassOptionsToClass{\CurrentOption}{article}}
% procesa los parametros
\ProcessOptions
% La clase se basa en la definicion de la clase book
% \LoadClass[letterpaper]{book}
% \LoadClass[letterpaper]{report}
\LoadClass[letterpaper,11pt]{article}



\pagestyle{plain}
%% Estableciendo el esquema de la pagina
%% ---------------------------------------
\setlength{\voffset}{-15.4mm}          % Margen de impresion superior a 10 mm
\setlength{\hoffset}{-15.4mm}         % Margen de impresion izquierdo a 10 mm
\setlength{\oddsidemargin}{5.0mm}     % Espacio entre el margen izquierdo y el inicio del texto,
                                      % El texto comienza a 30 mm
\setlength{\topmargin}{2.0mm}         % Espacio entre el margen superior y el encabezado
\setlength{\headheight}{7mm}         % Alto del espacio para el encabezado
\setlength{\headsep}{5.0mm}	          % Espacio entre le encabezado y el inicio del texto
\setlength{\textheight}{233.0mm}      % Establece el alto del espacio que se usara para el texto
\setlength{\textwidth}{185.9mm}       % Establece el ancho del espacio que se usara para el texto
\setlength{\marginparsep}{4.0mm}      % Espacio entre el fin del texto y las notas al margen
\setlength{\marginparwidth}{16.0mm}   % Ancho del espacio para las notas al margen
\setlength{\footskip}{10mm}           % Espacio del fin del texto hasta el fin del pie de pagina
\setlength{\evensidemargin}{4.6mm}    % Espacio entre el margen izquierdo y el inicio del texto


\setlength\headheight{0pt} \setlength\headsep{36pt}
\thispagestyle{plain} \pagestyle{plain}

\flushbottom \twocolumn \sloppy


%% Indicando los paquetes necesarios para la creación del documento
\RequirePackage{graphicx}
\RequirePackage[table]{xcolor}
\RequirePackage[spanish]{babel}
\RequirePackage[utf8]{inputenc}

\usepackage{longtable}
\usepackage{multirow}
\usepackage{multicol}
\usepackage{tcolorbox}
\usepackage{hhline}
\usepackage{pdfpages}
\usepackage[nottoc,numbib]{tocbibind}
\usepackage{array,colortbl,tabularx}
\usepackage{makeidx}
\usepackage{pgfplotstable}
\usepackage{enumerate}
\usepackage{xifthen}



%% Defieniedo los colores de la Universidad Nacional según el manual de estilo
%% - -- --- ----- ------- ----------- ------------- ----------- ------- ----- --- -- -

% Colores universidad
% - -- --- ----- ------- ----- --- -- -
\xdefinecolor{EncabezadoPrincipal}  {RGB}{   0, 150,  66}  % #009539FF
\xdefinecolor{EncabezadoSecundario} {RGB}{  37, 166,  89}  % #25A659FF
\xdefinecolor{Resaltar}             {RGB}{ 234,  15,   9}  % #EA0F09
\xdefinecolor{FuenteOscuro}         {RGB}{  12,  12,  12}  % #0C0C0C
\xdefinecolor{FondoClaro}           {RGB}{ 191, 189, 190}  % #BFBDBE


\xdefinecolor{VerdeInstitucional}{RGB}{   0, 150,  66}  % #009539FF
\xdefinecolor{VerdeClaroUno}     {RGB}{  37, 166,  89}  % #25A659FF
\xdefinecolor{VerdeClaroDos}     {RGB}{ 121, 189, 129}  % #79BD81FF
\xdefinecolor{VerdeClaroTres}    {RGB}{ 173, 212, 173}  % #ADD4ADFF
\xdefinecolor{VerdeClaroCuatro}  {RGB}{ 218, 235, 215}  % #DAEBD7FF
\xdefinecolor{VerdeOscuroUno}    {RGB}{   0, 128,  50}  % #008032FF
\xdefinecolor{VerdeOscuroDos}    {RGB}{   0, 107,  42}  % #006B2AFF
\xdefinecolor{VerdeOscuroTres}   {RGB}{   0,  82,  32}  % #005220FF
\xdefinecolor{VerdeOscuroCuatro} {RGB}{   0,  56,  20}  % #003814FF

\xdefinecolor{AmarilloUno}       {RGB}{ 250, 186,   0}  % #FABA00FF
\xdefinecolor{AmarilloDos}       {RGB}{ 212, 157,   0}  % #D49D00FF

\xdefinecolor{NaranjaUno}        {RGB}{ 235, 106,  10}  % #EB6A0AFF
\xdefinecolor{NaranjaDos}        {RGB}{ 222, 124,  10}  % #DE7C0AFF

\xdefinecolor{Rojo}              {RGB}{ 226,   0,  26}  % #E2001AFF
\xdefinecolor{Cafe}              {RGB}{ 167,  76,  33}  % #A74C21FF

\xdefinecolor{AzulUno}           {RGB}{   0,  64, 141}  % #00408DFF
\xdefinecolor{AzulDos}           {RGB}{   0, 106, 178}  % #006AB2FF
\xdefinecolor{AzulTres}          {RGB}{   0, 121, 183}  % #0079B7FF

\xdefinecolor{Negro}             {RGB}{  0,   0,   0}  % #000000 / 000000
\xdefinecolor{GrisUno}           {RGB}{  33,  33,  33}  % #212121FF
\xdefinecolor{GrisDos}           {RGB}{  74,  74,  74}  % #4A4A4AFF
\xdefinecolor{GrisTres}          {RGB}{ 112, 112, 112}  % #707070FF
\xdefinecolor{GrisCuatro}        {RGB}{ 140, 140, 140}  % #8C8C8CFF
\xdefinecolor{GrisCinco}         {RGB}{ 163, 163, 163}  % #A3A3A3FF
\xdefinecolor{GrisSeis}          {RGB}{ 185, 185, 185}  % #B9B9B9FF
\xdefinecolor{GrisSiete}         {RGB}{ 209, 209, 209}  % #D1D1D1FF
\xdefinecolor{GrisOcho}          {RGB}{ 230, 230, 230}  % #E6E6E6FF
\xdefinecolor{GrisNueve}         {RGB}{ 245, 245, 245}  % #E6E6E6FF
\xdefinecolor{Blanco}            {RGB}{255, 255, 255}  % #FFFFFF / FFFFFF

%% Defiendo la presentacion de la primera pagina de cada capitulo
%% ----------------------------------------------------------------
\usepackage{fncychap} % defino mi propio estilo

% Se requiere le paquete TikZ para el manejo de graficos y su distribución
\RequirePackage{tikz}
\usetikzlibrary{arrows,arrows.meta,automata,backgrounds,calendar,chains,decorations,fadings,matrix,mindmap,patterns,petri,plotmarks,positioning,shadows,shapes,shapes.arrows,shapes.geometric,shapes.misc,spy,trees}

%% Paquetes para barras de decoración al inicio y final de la página
%% - -- --- ----- ------- ----------- ------------- ----------- ------- ----- --- -- -
%\RequirePackage{showframe}
% \RequirePackage[all]{background}

\newcommand{\MyGraphicLogo}{% For imported graphic logo
	\begin{tikzpicture}[remember picture,overlay]
        \node[opacity=0.45] at (20,0.0) {\includegraphics[height=1.8cm]{plantilla/LogoHorizontalGris.png}};
  		\fill[GrisOcho] (0, -27.15) rectangle (28, -27.75);
        % \fill[black!10!white, path fading=fade bottom] (0, 1.5) rectangle (28, 2);
	\end{tikzpicture}
}

% \SetBgContents{\MyGraphicLogo}             % Select included image
% \SetBgPosition{current page.north west}    % Select location
% \SetBgOpacity{1.0}                         % Select opacity
% \SetBgAngle{0.0}                           % Select rotation of logo
% \SetBgScale{1.0}                           % Select scale factor of logo

\usepackage{watermark}
\thiswatermark{\centering \put(430,-40){\includegraphics[height=1.5cm]{plantilla/LogoHorizontalGris.png}} }



\newcommand{\firmaequipo}[1]{\gdef\@firmaequipo{#1}}
\newcommand{\@firmaequipo}{\@latex@warning@no@line{No \noexpand\firmaequipo given}}



%%First Section
\def\title#1{\gdef\@title{ #1 \\[15pt]{\textmd {\textbf }}\\}}
\newcommand{\subtitle}[1]{\\ \fontsize{13}{15}\selectfont \textit{#1 } }

% \def\keywords#1{\gdef\@keywords{\small Keywords: \hspace{0.388cm} \begin{minipage}[t]{5.45in} \fontsize{9}{11}\selectfont \vspace{-0.22cm} #1 \\ \end{minipage}}}

\newcommand{\keywords}[1]{\gdef\@keywords{
\small Keywords: \hspace{0.388cm} \begin{minipage}[t]{5.45in} \fontsize{9}{11}\selectfont \vspace{-0.22cm} #1 \\ \end{minipage}}}
\newcommand{\@keywords}{\@latex@warning@no@line{No \noexpand\keywords given}}

%\gdef\@mykeywords{}
% \def\abstract#1{\gdef\@abstract{\ \\ \small Abstract: \hspace{0.6cm} \begin{minipage}[t]{5.45in}  \fontsize{9}{11}\selectfont \vspace{-0.22cm} #1 \end{minipage} }}

\renewcommand{\abstract}[1]{\gdef\@abstract{
\ \\ \small Abstract: \hspace{0.6cm} \begin{minipage}[t]{5.45in}  \fontsize{9}{11}\selectfont \vspace{-0.22cm} #1 \end{minipage}}}
\newcommand{\@abstract}{\@latex@warning@no@line{No \noexpand\abstract given}}


%%%%%%%
\def\sup#1{$^{#1}$}

\newcommand{\authorname}[1]{\fontsize{11}{13}\selectfont #1 \\ }%\addtocounter{authorcounter}{1}}
\newcommand{\affiliation}[1]{\begin{minipage}[t]{6.2in} \centering \fontsize{9}{11}\selectfont \textit{ #1} \end{minipage} \\}
\newcommand{\email}[1]{\fontsize{9}{11}\selectfont  \textit{#1} \\[12pt]}


\renewcommand*{\maketitle}[1][]{\par
    
    
    \begingroup
    % to fill two columns
    \twocolumn[
        \centering {\LARGE\bf \@title \par}
        \vskip -0.07in

        \centering\@author
        \vskip 0.35in

        \@abstract
        \vskip 0.16in

        \@keywords
        
        \vspace{32pt}

    ]
    \@thanks
    \endgroup
    \let\maketitle\relax \let\@maketitle\relax
    \gdef\@thanks{}\gdef\@author{}\gdef\@title{}\let\thanks\relax
        
}

\usepackage{epsfig}
\newcommand\orcidAuthor[1]{
\hspace*{-1mm}\epsfig{file=plantilla/orcid.eps,width=0.3cm}\thanks{\protect\epsfig{file=plantilla/orcid.eps,width=0.3cm}~https://orcid.org/#1}\hspace*{-1mm}
}



\makeatother





%% Encabezados con el paquete fancyhdr
%% -------------------------------------
\RequirePackage{fancyhdr}                  % Incluye el paquete fancy headings

\pagestyle{fancy}                          % indica que la pagina sera de estilo fancy
\fancyhf{}                                 % blanqueé los campos de fancyhdr

% \fancyhead[L]{\nouppercase \leftmark}     % Indica que el encabezado de las paginas a la derecha es el nombre de la
                                          % seccion
\fancyfoot[R]{\thepage}	                  % Indica que la numeracion de las paginas es en el pie de pagina y en las
                                          % paginas pares es a la izquierda y en las impares es a la derecha
\fancyfoot[L]{\firmaequipo}

\renewcommand{\headrulewidth}{0.0pt}       % indica el grosor de la linea de separacion de el encabezado
\renewcommand{\footrulewidth}{0.5pt}       % indica el grosor de la linea de separacion del pie de pagina

% \makeatletter
\fancypagestyle{plain}{
    % \fancyhf{}
% 	\fancyhead[L]{\leftmark}
	\fancyfoot[R]{\thepage}
        \fancyfoot[L]{\firmaequipo}
	\renewcommand{\headrulewidth}{0.0pt}

}


\newcommand{\nota}[1]{
	\textbf{Nota:} #1.
}

\newcommand{\sw}[1]{
    \textit{#1}
}

\newcommand{\preg}[2]{
    (\textbf{#1 \%}) #2
}

%% Cuadro de respuesta para los examenes
\newcommand{\answerbox}[1]{
	\begin{framed}
		\vspace*{#1}
	\end{framed}
}



\usepackage{listings}
% defino la forma en la que se vera el codigo con lstlisting

\lstset{language=C}
\definecolor{lightgray}{rgb}{0.95,0.95,0.95}
\definecolor{darkgreen}{rgb}{0.1,0.55,0.15}
\definecolor{darkgray}{rgb}{0.1,0.1,0.1}
\definecolor{bluepale}{rgb}{0.2,0.3,0.8}
\lstset{backgroundcolor=\color{GrisNueve}}
\lstset{basicstyle=\ttfamily\footnotesize}
\lstset{commentstyle=\rmfamily\itshape\color{bluepale}}
\lstset{tabsize=2}
\lstset{frame=single}
\lstset{breaklines=true}
\lstset{keywordstyle=\color{magenta}\bfseries}
\lstset{showspaces=false, showstringspaces=false}
\lstset{captionpos=b}
