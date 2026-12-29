# -*- coding: utf-8 -*-
"""Las órdenes de LaTeX que puede llevar una fórmula del informe. Es una lista CERRADA.

LuaLaTeX ejecuta lo que se le escriba (`\\directlua`), y una fórmula puede venir de un documento de
otra persona. Hasta el 29-12-2026 había una lista de órdenes prohibidas, y diez formas la
esquivaban, comprobado componiendo el PDF: `^^5cdirectlua` (en TeX, `^^5c` es la barra),
`\\begin{directlua}`, `\\ExplSyntaxOn`, `\\UseName`… El vocabulario de una fórmula se conoce, así que
aquí se dice lo que SÍ vale; lo demás se escribe tal cual, como código (`md_a_latex.formula_segura`).

DE DÓNDE SALE: de lo que compone la pantalla (KaTeX, el que trae Streamlit) y además define el
preámbulo del informe, menos lo que no es de fórmulas (`\\def`, `\\href`, `\\char`…) y `\\empty`,
que en LaTeX no escribe nada. Más siete que aparecían en lo grabado. De las 21 207 fórmulas
distintas grabadas hasta esa fecha, no quita ninguna que saliera compuesta.
"""
from __future__ import annotations

ORDENES = frozenset("""
AA aa above AE ae allowbreak Alpha alpha And arccos arcsin arctan arctg arg atop backepsilon begin
Beta beta bf Big big bigcirc Bigg bigg Biggl biggl Biggm biggm Biggr biggr Bigl bigl Bigm bigm
Bigr bigr binom bmod boldsymbol Box boxed brace brack bullet c cal cdots cfrac Chi chi choose circ
clap colon color colorbox copyright cos cosec cosh cot cotg coth cr csc dag dbinom ddag deg Delta
delta det dfrac Diamond diamond digamma dim displaylines displaystyle dots dotsb dotsc dotsi dotsm
dotso emph emptyset end enskip enspace Epsilon epsilon Eta eta eth exp fbox fcolorbox footnotesize
frac framebox Gamma gamma gcd ge genfrac gets gt H hbar hbox hdots hline hom hphantom hskip hspace
Huge huge i idotsint iff impliedby implies inf injlim intop Iota iota it j Kappa kappa ker kern
Lambda lambda land LARGE Large large LaTeX ldotp ldots le leadsto left lg lhd lim liminf limits
limsup llap ln lnot log lor lq lt lVert lvert mathbb mathbf mathbin mathcal mathchoice mathclose
mathellipsis mathfrak mathinner mathit mathnormal mathop mathopen mathord mathpunct mathrel
mathring mathrm mathscr mathsf mathsfit mathstrut mathtt max medspace middle min mkern mod mskip
mspace Mu mu N negmedspace negthickspace negthinspace neq nobreak nobreakspace nolimits normalsize
not Nu nu O o OE oe of Omega omega Omicron omicron operatorname operatornamewithlimits over
overline overset owns P phantom Phi phi Pi pi pmb pmod pod pounds Pr projlim Psi psi Q qquad quad
R r raisebox Relbar relbar rhd Rho rho right rlap rm root rq rule rVert rvert S scriptscriptstyle
scriptsize scriptstyle sec sf Sigma sigma sin sinh small smallint smallsetminus smash space ss
stackrel substack sup tan tanh Tau tau tbinom TeX text textasciicircum textasciitilde
textbackslash textbar textbardbl textbf textbraceleft textbraceright textcircled textcolor
textcopyright textdagger textdaggerdbl textdegree textdollar textellipsis textemdash textendash
textgreater textit textless textmd textnormal textquotedblleft textquotedblright textquoteleft
textquoteright textregistered textrm textsf textsterling textstyle texttt textunderscore textup
tfrac tg th Theta theta thickspace thinspace tiny to triangle tt u underbar underline underset
unlhd unrhd Upsilon upsilon v varDelta varepsilon varGamma varinjlim varkappa varLambda varliminf
varlimsup varOmega varPhi varphi varPi varpi varprojlim varPsi varrho varSigma varsigma varTheta
vartheta varUpsilon varXi vcenter vphantom Xi xi xleftarrow xrightarrow Z Zeta zeta

acute aleph amalg angle approx approxeq ast asymp backprime backsim backsimeq backslash bar
barwedge Bbbk because beth between bigcap bigcup bigodot bigoplus bigotimes bigsqcup bigstar
bigtriangledown bigtriangleup biguplus bigvee bigwedge blacktriangle blacktriangledown
blacktriangleleft blacktriangleright bot bowtie boxdot boxminus boxplus boxtimes breve Bumpeq
bumpeq Cap cap cdot cdotp check checkmark circeq circledast circledcirc circleddash clubsuit
Coloneq coloneq complement cong coprod Cup cup curlyeqprec curlyeqsucc curlyvee curlywedge
curvearrowleft curvearrowright dagger daleth dashv ddagger ddddot dddot ddot ddots diagdown diagup
diamondsuit div divideontimes dot Doteq doteq dotplus doublebarwedge Downarrow downarrow
downdownarrows downharpoonleft downharpoonright ell eqcirc eqcolon eqsim eqslantgtr eqslantless
equiv exists fallingdotseq Finv flat forall frown Game geq geqq geqslant gg ggg gimel gnapprox
gneq gneqq gnsim grave gtrapprox gtrdot gtreqless gtreqqless gtrless gtrsim hat heartsuit
hookleftarrow hookrightarrow hslash iiiint iiint iint Im imageof imath in infty int intercal jmath
Join langle lBrace lbrace lbrack lceil Leftarrow leftarrow leftarrowtail leftharpoondown
leftharpoonup leftleftarrows Leftrightarrow leftrightarrow leftrightarrows leftrightharpoons
leftrightsquigarrow leftthreetimes leq leqq leqslant lessapprox lessdot lesseqgtr lesseqqgtr
lessgtr lesssim lfloor lgroup ll llcorner Lleftarrow lll lmoustache lnapprox lneq lneqq lnsim
Longleftarrow longleftarrow Longleftrightarrow longleftrightarrow longmapsto Longrightarrow
longrightarrow looparrowleft looparrowright lparen lrcorner Lsh ltimes maltese mapsto mathsterling
measuredangle mho mid models mp multimap nabla natural ncong ne nearrow neg nexists ngeq ngtr ni
nLeftarrow nleftarrow nLeftrightarrow nleftrightarrow nleq nless nmid notin nparallel nprec
nRightarrow nrightarrow nsim nsubseteq nsucc nsupseteq ntrianglelefteq ntrianglerighteq nVDash
nVdash nvDash nvdash nwarrow odot oiiint oiint oint ominus oplus origof oslash otimes overbrace
overleftarrow overleftharpoon overleftrightarrow overrightarrow overrightharpoon parallel partial
perp pitchfork pm prec precapprox preccurlyeq preceq precnapprox precneqq precnsim precsim prime
prod propto rangle rBrace rbrace rbrack rceil Re rfloor rgroup Rightarrow rightarrow
rightarrowtail rightharpoondown rightharpoonup rightleftarrows rightleftharpoons rightrightarrows
rightsquigarrow rightthreetimes risingdotseq rmoustache rparen Rrightarrow Rsh rtimes searrow
setminus sharp sim simeq smile spadesuit sphericalangle sqcap sqcup sqrt sqsubset sqsubseteq
sqsupset sqsupseteq star Subset subset subseteq subseteqq subsetneq subsetneqq succ succapprox
succcurlyeq succeq succnapprox succneqq succnsim succsim sum Supset supset supseteq supseteqq
supsetneq supsetneqq surd swarrow therefore tilde times top triangledown triangleleft
trianglelefteq triangleq triangleright trianglerighteq twoheadleftarrow twoheadrightarrow ulcorner
underbrace underleftarrow underleftrightarrow underrightarrow Uparrow uparrow Updownarrow
updownarrow upharpoonleft upharpoonright uplus upuparrows urcorner varnothing vartriangle
vartriangleleft vartriangleright Vdash vDash vdash vdots vec vee veebar Vert vert Vvdash wedge
widecheck widehat widetilde wp wr
""".split())

#: los entornos que valen dentro de una fórmula
ENTORNOS = frozenset("""
aligned gathered split cases dcases rcases matrix pmatrix bmatrix Bmatrix vmatrix Vmatrix
smallmatrix array alignedat subarray
""".split())
