# Calculadora Accesible (Jansen Calculator)

Calculadora científica y simbólica de escritorio diseñada **para usarse con lector de pantalla** (NVDA, JAWS) y solo con teclado. No se limita a dar el resultado: explica **paso a paso** cómo se llega a él, en texto plano y ordenado para que se pueda leer línea por línea.

Está construida con **Python + wxPython** (interfaz nativa y accesible en Windows) y **SymPy** (motor de matemática simbólica).

Disponible en **español e inglés** (interfaz, explicaciones y ayuda). Los resultados se pueden **copiar** y **exportar** a HTML con fórmulas MathML accesibles, LaTeX, Markdown, JSON o texto plano, y quedan en un **historial** que se conserva entre sesiones.

---

## Índice

- [Funcionalidades](#funcionalidades)
- [Accesibilidad](#accesibilidad)
- [Atajos de teclado](#atajos-de-teclado)
- [Cómo escribir expresiones](#cómo-escribir-expresiones)
- [Ejemplos de uso](#ejemplos-de-uso)
- [Instalación y ejecución](#instalación-y-ejecución)
- [Compilar el ejecutable e instalador](#compilar-el-ejecutable-e-instalador)
- [Publicar una versión (actualizaciones automáticas)](#publicar-una-versión-actualizaciones-automáticas)
- [Arquitectura](#arquitectura)
- [Añadir una operación](#añadir-una-operación)
- [Editar los textos en español](#editar-los-textos-en-español)
- [Traducir a otro idioma](#traducir-a-otro-idioma)
- [Pruebas](#pruebas)
- [Limitaciones conocidas](#limitaciones-conocidas)
- [Licencia](#licencia)

---

## Funcionalidades

### Aritmética y álgebra básica (**Calcular → Aritmética y expresiones**)

| Operación | Qué hace |
|---|---|
| **Evaluar** | Calcula expresiones numéricas operación a operación, en el orden de la jerarquía (paréntesis y funciones, potencias, multiplicaciones y divisiones, sumas y restas, de izquierda a derecha), con la regla de cada una: fracciones con denominador común y simplificación, regla de los signos, potencias desarrolladas (`2^3 = 2*2*2 = 8`), raíces (`sqrt(8) = 2*sqrt(2)`) y valores exactos conocidos (`sin(pi/2) = 1`). Si el resultado es irracional (por ejemplo `2*pi` o `sqrt(2)`), muestra el valor exacto **y** una aproximación decimal. Rechaza expresiones con variables y sugiere usar *Simplificar*. |
| **Simplificar** | Reduce expresiones algebraicas paso a paso: desarrolla los paréntesis (propiedad distributiva, cuadrado de un binomio, suma por diferencia), agrupa los términos semejantes con la cuenta de los coeficientes (`2*x + 5*x = (2 + 5)*x = 7*x`), suma fracciones con el mínimo común denominador, factoriza y cancela (diciendo para qué valores no vale) y señala las identidades (`exp(log(x)) = x`, `sin(x)^2 + cos(x)^2 = 1`). |
| **Factorizar** | Factoriza polinomios sobre los racionales explicando cada caso escolar con sus cuentas: factor común (cada término dividido), diferencia de cuadrados, trinomio cuadrado perfecto (comprobando el término central), trinomio `x²+bx+c` (dos números que suman `b` y multiplican `c`), `ax²+bx+c` (discriminante y raíces), suma o diferencia de cubos, agrupación y **Ruffini** (raíces racionales posibles y la tabla). Cada factor se vuelve a factorizar y al final se comprueba multiplicando. Si un polinomio de grado 2 no se factoriza, lo justifica con el discriminante. |

### Cálculo (**Calcular → Cálculo diferencial** y **Límites, integrales y EDO**)

| Operación | Qué hace |
|---|---|
| **Derivar** | Deriva y explica cada regla sin saltos, siempre en el mismo orden: **Regla** (el enunciado general, antes de aplicarlo), **En este caso** (qué parte de la expresión es la base, el exponente, `u`, `v`...), la sustitución con las cuentas intermedias (`3 - 1 = 2`, `3 * 4 = 12`, por qué `sqrt(x)` es `x^(1/2)`) y **Queda** (cómo queda la expresión). Las partes de una regla compuesta se derivan antes, cada una en su paso y con su nombre ("u del producto", "v del cociente"). Reglas: constante, variable, suma, factor constante, potencia (también raíces y exponentes negativos), producto, cociente, cadena, exponencial `e^u` y `a^u`, funciones elementales (`sin`, `log`, `atan`...) y potencia general `u(x)^v(x)` (derivación logarítmica). |
| **Derivada de orden N** | Calcula derivadas sucesivas y explica cada una con el mismo paso a paso que **Derivar**, con su nombre (`f'(x)`, `f''(x)`...) y de cuál sale (si la explicación se hace demasiado larga, desde ahí muestra solo cada resultado, con un aviso). Simplifica cada pocos pasos para que el resultado no crezca sin control. |
| **Integrar** | Integral indefinida (con `+ C`). Explica cada regla con el mismo formato que las derivadas (**Regla**, **En este caso**, las cuentas y **Queda**): potencia (`2 + 1 = 3`, dividir entre `3/2` es multiplicar por `2/3`), factor constante, suma, integrales de la tabla con su comprobación derivando, cambio de variable (qué es `u`, cuánto vale `du` y qué parte del integrando se cambia por `du`, con su signo y su constante), integración por partes (`u`, `dv`, `du`, `v` y la integral que queda), partes cíclica (despejando la integral) y funciones reescritas (identidades, fracciones). Los cocientes de polinomios se integran por **fracciones parciales**, como en clase: simplificar la fracción si numerador y denominador comparten un factor, comparar grados y dividir los polinomios (cada término del cociente, cada producto y cada resta), factorizar el denominador con los pasos de **Factorizar** y clasificar cada factor (lineal, lineal repetido, cuadrático sin raíces reales), plantear los coeficientes `A`, `B`..., multiplicar por el denominador común, hallarlos sustituyendo las raíces (todos los términos menos uno se anulan) e igualando coeficientes, y integrar cada fracción simple (logaritmos, potencias, y logaritmo más arcotangente completando el cuadrado). Las raíces `sqrt(a^2 - x^2)`, `sqrt(a^2 + x^2)` y `sqrt(x^2 - a^2)` se integran por **sustitución trigonométrica** (`x = a*sin(t)`, `a*tan(t)` o `a*sec(t)`): el caso, `dx`, la raíz simplificada con la identidad pitagórica (diciendo en qué intervalo de `t` se toma positiva), la integral en `t` (con el mismo paso a paso, o una tabla de integrales trigonométricas con su comprobación) y la vuelta a `x` con el **triángulo rectángulo**: sus lados (el tercero por Pitágoras), cada razón que aparece y la sustitución sin operar antes del resultado. Termina con la constante de integración. Avisa si no existe solución cerrada o si aparecen funciones especiales (`erf`, `Ei`, `Si`, …). |
| **Integral definida** | Pide el límite inferior y el superior (números, expresiones como `pi/2`, o `oo`/`-oo`). Si la función es continua en un intervalo acotado, aplica la **regla de Barrow**: explica la primitiva, sustituye cada límite en `F` (`F(1) = 1^3/3 = 1/3`) y resta. Si un límite es infinito o la función no es continua en el intervalo, la trata como **integral impropia**: la divide en tramos en los puntos de discontinuidad, toma el límite de la primitiva en cada extremo impropio e indica si **converge o diverge** (por ejemplo, `1/x^2` entre -1 y 1 diverge; aplicar Barrow sin mirar daría -2). Si no hay primitiva elemental, da una aproximación decimal. |
| **Límite** | Calcula límites en un punto, en `±∞` y **laterales** (`2+`, `2-`). Un enrutador elige la estrategia didáctica más adecuada (ver abajo) y, si ninguna aplica, el **modo general**. Todas explican con el mismo formato que derivadas e integrales: primero la sustitución directa y la forma que sale (`0/0`, `∞/∞`, `∞ - ∞`, `k/0`), y después cada transformación con su regla y sus cuentas, hasta el valor. |
| **Recta tangente y normal** | Pide el punto `x₀` (`1`, `-2`, `pi/4`). Calcula el punto de tangencia `(x₀, f(x₀))` operación a operación, deriva `f(x)` con el paso a paso de **Derivar**, evalúa la pendiente `m = f'(x₀)`, plantea la ecuación punto-pendiente `y - y₀ = m*(x - x₀)` y la despeja hasta `y = m*x + b`; después la pendiente de la normal `m_n = -1/m` y su ecuación, y comprueba que las dos rectas pasan por el punto y que `m*m_n = -1`. Si `m = 0`, la normal es vertical (`x = x₀`); si la pendiente es infinita (`sqrt(x)` en 0), la tangente es vertical. Si la función no está definida en el punto o tiene un pico (`abs(x)` en 0), lo dice. Las rectas se comparan con las de SymPy. |
| **Extremos y crecimiento** | Estudia `f(x)`: el **dominio** (los valores que anulan un denominador), la derivada con el paso a paso de **Derivar**, los **puntos críticos** resolviendo `f'(x) = 0` (una fracción vale 0 si su numerador vale 0; `exp(u)` nunca vale 0; el numerador se resuelve como una ecuación o, si es de grado 3 o más, se factoriza antes y se aplica el producto nulo), una **tabla de signos** de `f'` con un número de prueba por intervalo y el signo de cada factor (creciente si `f' > 0`, decreciente si `f' < 0`), el **criterio de la primera derivada** (máximo si `f'` pasa de + a -, mínimo si pasa de - a +, con `f(x₀)` operado) y el de la **segunda derivada** (`f''(x₀)` y su signo; en los cocientes se omite, porque sería larga y solo confirmaría). Un punto crítico sin cambio de signo (`x^3` en 0) no es extremo: la función sigue creciendo. Para otras funciones (`x*log(x)`), el resultado de SymPy sin pasos. |
| **Polinomio de Taylor** | Pide el orden `n` (de 0 a 15) y el punto `x₀`. Enuncia la fórmula `P_n(x) = Σ f⁽ᵏ⁾(x₀)/k!·(x - x₀)ᵏ` (de Maclaurin si `x₀ = 0`), calcula cada derivada a partir de la anterior con el paso a paso de **Derivar** (como **Derivada de orden N**: si se hace demasiado larga, solo los resultados) y explica cada término en su paso: `f⁽ᵏ⁾(x₀)` con sus cuentas, el factorial desarrollado (`3! = 1*2*3 = 6`), el coeficiente y el término; si `f⁽ᵏ⁾(x₀) = 0`, el término no aparece. El polinomio se escribe en potencias de `(x - x₀)` sin desarrollar (`2 + (x - 4)/4 - (x - 4)^2/64`), también en LaTeX, y se compara con `series` de SymPy. |
| **Derivada implícita** | `dy/dx` de una curva escrita como ecuación, `F(x, y) = G(x, y)` (`x^2 + y^2 = 25`). Se derivan los dos lados respecto a `x`, término a término con el paso a paso de **Derivar**: lo que solo tiene `x`, como siempre; lo que tiene `y`, con la **regla de la cadena**, que añade el factor `y'`; y un producto de una parte con `x` y otra con `y` (`6*x*y`), con la **regla del producto**. Después se **despeja `y'`**: pasar términos, sacar `y'` factor común, dividir (suponiendo que el divisor no es 0) y simplificar el factor común, sin cambiar signos sin decirlo. Con otras letras (`t^2 + s^2 = 4`), `y` es la dependiente si aparece; si no, se dice cuál se toma. Se compara con `idiff` de SymPy; los términos que mezclan `x` e `y` (`sin(x*y)`) se resuelven sin pasos, con una nota. |
| **Ecuación diferencial** | Ecuaciones diferenciales ordinarias escritas con `y'` o `dy/dx` (`y' = 2*x*y`), con condiciones iniciales opcionales detrás de una coma (`y' = 2*x*y, y(0) = 3`). Una sola operación que reconoce el tipo y explica por qué. **Separables**, `y' = g(x)*h(y)`: separar las variables (`(1/y) dy = 2*x dx`), integrar cada lado con el paso a paso de **Integrar** (fracciones parciales incluidas), escribir `log(Abs(u))` y juntar las dos constantes en una, y **despejar `y`** deshaciendo cada función con su inversa, con la constante renombrada a la vista (`2*C` y `±exp(C)` siguen siendo una constante, `C`). Las **soluciones constantes** (`h(y) = 0`, también familias como `y = pi*k + pi/2`) se dicen aparte, y si salen de la general con algún `C`. **Lineales de primer orden**, `y' + P(x)*y = Q(x)`: la forma estándar a partir de la ecuación escrita (agrupar y dividir entre lo que multiplica a `y'`), el **factor integrante** `m(x) = exp(∫ P dx)` con los pasos de su integral (sin valor absoluto: basta uno), la multiplicación que deja el lado izquierdo como `(m*y)'` (comprobando que `m' = m*P`), la integral de `m*Q` y el despeje de `y`. **Homogéneas**, `y' = F(y/x)`: la comprobación de que `f(t*x, t*y) = f(x, y)`, `F(u)` con `y = u*x`, la derivada `y' = u + x*u'` (regla del producto), la separable en `u` y la vuelta a `y` (las implícitas, con los logaritmos juntos: `log(sqrt(x^2 + y^2)) - atan(y/x) = C`). **De Bernoulli**, `y' + P(x)*y = Q(x)*y^n`: `P`, `Q` y `n`, la división entre `y^n`, el cambio `v = y^(1 - n)` con su derivada por la regla de la cadena (`v' = -y'/y^2`), la lineal en `v` (con todos los pasos del factor integrante) y la vuelta a `y`; `y = 0` se dice aparte si `n > 0`, y con `n` fraccionario (`sqrt(y)`) se dice dónde vale la solución. **Exactas**, también escritas en forma diferencial (`(2*x*y + 3) dx + (x^2 - 1) dy = 0`): `M` y `N`, la comprobación `M_y = N_x` (y si no se cumple, un **factor integrante** que solo depende de `x` o de `y`, con su integral y la comprobación de que ya es exacta), `F` integrando `M` respecto a `x` más `g(y)`, `g'(y)` con `F_y = N`, la solución `F(x, y) = C` y, si se puede, el despeje de `y`. **Reducibles a separables**, `y' = F(a*x + b*y + c)`: el cambio `u = a*x + b*y + c`, la separable en `u` y la vuelta a `y`. **Lineales de orden superior con coeficientes constantes** (`y'' - 3*y' + 2*y = 0`, `y''' - y = 0`): la **ecuación característica** (probando `y = exp(r*x)`), sus **raíces** con la fórmula y el discriminante `D` (reales, doble o complejas `a ± b*i`) o, de grado 3 o más, factorizando con los pasos de **Factorizar**, y lo que aporta cada una (`exp(r*x)`, `x*exp(r*x)`, `exp(a*x)*cos(b*x)`...). Si hay `g(x)` hecha de polinomios, exponenciales, senos y cosenos, **coeficientes indeterminados**: la forma de `y_p` (multiplicada por `x^m` si ya está en la homogénea), sus derivadas, la sustitución agrupando cada función, el sistema de coeficientes resuelto por sustitución y `y = y_h + y_p`. Si `g(x)` es de otro tipo (`tan(x)`, `1/cos(x)`, `exp(x)/x`), en orden 2, **variación de parámetros**: `y1`, `y2` y sus derivadas, `f` (g dividida entre lo que multiplica a `y''`), el **wronskiano** `W = y1*y2' - y2*y1'` con su cuenta, `u1' = -y2*f/W`, `u2' = y1*f/W`, sus integrales con los pasos de **Integrar** y `y_p = u1*y1 + u2*y2`. **Cauchy-Euler** (`x^2*y'' - 2*x*y' + 2*y = 0`): `y = x^r` (para `x > 0`), la **ecuación indicial** sin operar y operada, sus raíces y lo que aporta cada una (`x^r`, `x^r*log(x)`, `x^a*cos(b*log(x))`...); si hay `g(x)`, variación de parámetros. **Reducción de orden** con una solución conocida (`x^2*y'' - 3*x*y' + 4*y = 0, y1 = x^2`): se comprueba `y1`, se divide para tener `P(x)`, el cambio `y = u*y1` deja una ecuación de primer orden en `u'`, `u' = exp(-∫ P dx)/y1^2`, y `y2 = u*y1` (con `g(x)`, después variación de parámetros). **Transformada de Laplace** (con la palabra `laplace` y las condiciones en 0, y siempre que haya escalones `heaviside(t - c)` o deltas `dirac(t - c)`): la transformada de cada derivada con las condiciones, la de `g` con la tabla, el despeje de `Y(s)`, las fracciones simples con los pasos de las integrales, la inversa término a término (completando el cuadrado) y el segundo teorema de traslación; con saltos, la comprobación se hace por tramos. **Sistemas lineales** `X' = A*X` (ecuaciones separadas por punto y coma: `x' = x + 2*y; y' = 3*x + 2*y; x(0) = 1; y(0) = 0`): la matriz `A`, `det(A - r*I)` con su cuenta, los **valores propios** con los pasos de la característica, un **vector propio** para cada uno (con la fila que lo da), los complejos con su parte real e imaginaria, el doble con un vector generalizado, y las condiciones como un sistema para las constantes. **Series de potencias** (lineales de orden 2 con coeficientes polinómicos y `x = 0` punto ordinario, como Airy `y'' - x*y = 0`, o con la palabra `serie`): `y = Σ c[n]*x^n`, la sustitución con cada índice desplazado, la **recurrencia** `c[m + 2] = ...`, cada coeficiente con su cuenta y la serie agrupada por `C1` y `C2` hasta `x^6`. **Riccati** con una solución conocida (`y' = y^2 - 2*x*y + x^2 + 1, y1 = x`): `P`, `Q`, `R`, la comprobación de `y1`, el cambio `y = y1 + 1/v` y la lineal en `v`. **Clairaut** (`y = x*y' + y'^2`): con `p = y'`, la derivada `p'*(x + f'(p)) = 0`, la familia de rectas `y = C*x + f(C)` y la solución singular (en forma paramétrica si `p` no se despeja). **De orden 2 sin `y` o sin `x`** (`x*y'' = y'`, `y*y'' = y'^2`): con `p = y'` (y `y'' = p*dp/dy` si falta `x`), la ecuación de primer orden en `p` con todos sus pasos y la vuelta a `y`. Con condiciones `y(0) = 1, y'(0) = 2`, el sistema de las constantes `C1`, `C2`... Con una condición inicial, se sustituye, se despeja `C` (descartando el signo que no la cumple) y se da la solución particular. Al final, la **comprobación**: se deriva la solución y se sustituye en la ecuación. Si no se puede despejar `y`, la solución queda en forma implícita. Cada solución se comprueba con SymPy (`checkodesol`); los demás tipos, por ahora, los resuelve `dsolve` sin pasos, con una nota. |

**Estrategias de límites** (`calculo/lim_estrategias/`):

1. **Simplificación y cancelación**: factoriza numerador y denominador, muestra el factor común `(x - a)` y lo cancela (`(x - 2)*(x + 2)`...).
2. **Límites trigonométricos notables**: escribe la expresión como núcleo por resto (`sin(u)/u → 1`, `tan(u)/u → 1`, `(1−cos u)/u² → 1/2`), dice de dónde sale el resto y calcula su límite.
3. **Racionalización**: multiplica por el conjugado y muestra `(A - B)(A + B) = A² - B²` con las raíces de la expresión.
4. **Continuidad por composición**: `lim f(g(x)) = f(lim g(x))`, comprobando el dominio de `f` (log, sqrt, asin, acos, …); si el límite de dentro es notable, lo explica antes.
5. **Comparación de grados**: cocientes de polinomios cuando `x → ±∞`: términos principales, grados y signo de la divergencia.
6. **Modo general** (`general.py`), si ninguna aplica: sustitución directa, límites laterales (quitando el valor absoluto a cada lado), número entre cero con su signo, regla de L'Hôpital, formas `1^∞`, `0^0`, `∞^0` (`f^g = exp(g*log(f))`), `0*∞` y `∞ - ∞` reescritas como cociente, y el término de mayor grado de un polinomio. El valor siempre es el de SymPy: si la explicación no llega a él, se da el resultado con un aviso.

### Ecuaciones y álgebra lineal (**Calcular → Ecuaciones y sistemas** y **Matrices y álgebra lineal**)

| Operación | Qué hace |
|---|---|
| **Resolver ecuación o inecuación** | Una ecuación o inecuación de una variable, escrita en una línea con `=`, `<`, `>`, `<=` o `>=` (también `≤`, `≥`). Explica con el mismo formato (**Regla**, **En este caso**, las cuentas y **Queda**): **primer grado** (quitar paréntesis, agrupar, pasar términos cambiando de signo y dividir); **segundo grado** (forma general, discriminante con sus cuentas `(-5)^2 = 25 y 4*1*6 = 24` y, según el caso, factor común, ecuación incompleta, dos números que suman `b` y multiplican `c` o fórmula general, con la propiedad del producto nulo); **racionales** (restricciones del dominio, multiplicar por el MCM de los denominadores y descartar las raíces extrañas); **inecuaciones de primer grado** (al multiplicar o dividir por un negativo, el sentido se invierte y se dice); **inecuaciones de segundo grado** (puntos críticos y tabla de signos, intervalo a intervalo y factor a factor). La solución se escribe en palabras y en intervalos (`x < -1 o x > 3, es decir, (-∞, -1) ∪ (3, ∞)`), con la aproximación decimal de las raíces irracionales, y se comprueba sustituyendo en la ecuación original (en las inecuaciones, un número de cada intervalo y los extremos). El conjunto solución es siempre el de `solveset` de SymPy; otros tipos (grado 3, funciones) se resuelven sin pasos, con una nota. |
| **Sistemas (Gauss-Jordan)** | Resuelve sistemas lineales de cualquier tamaño, escritos como ecuaciones (una por línea) o como matriz aumentada `[[1,1,10],[1,-1,2]]`. Explica cada operación de fila (intercambio, normalización, eliminación) con la cuenta de cada elemento (`F2 → F2 - (-3)*F1: [-3 - (-3)*1, ...] = [0, ...]`) y la matriz resultante, prefiere pivotes `1` o `-1` para evitar fracciones, lee la solución fila a fila y la comprueba en las ecuaciones originales. Diagnostica con el teorema de Rouché-Frobenius: solución **única**, **infinitas** (con parametrización y grados de libertad) o **sin solución**. |
| **Sistema 2×2 por método clásico** | Resuelve sistemas de dos ecuaciones con dos incógnitas por **sustitución**, **igualación** o **reducción** (submenú *Calcular → Ecuaciones y sistemas → Sistema 2×2 por método clásico*), explicando cada paso como en clase, sin saltos: cada ecuación de primer grado se resuelve a la vista (quitar paréntesis, agrupar términos semejantes, pasar términos al otro lado cambiando de signo, dividir), y al final se comprueba la solución; también despeje, sustitución, eliminación y comprobación final. Detecta sistemas incompatibles e indeterminados. |
| **Matriz inversa (cofactores)** | Calcula la inversa por el método de la adjunta, para matrices de hasta 4×4: determinante por expansión de la fila 1 con sus cuentas, **todos** los cofactores (cada menor con su determinante y su signo), adjunta, división de cada elemento entre el determinante y comprobación `A·A⁻¹ = I`. Detecta matrices singulares y no cuadradas. |
| **Determinante (cofactores)** | Calcula el determinante de una matriz cuadrada (una fila por línea). 1x1: el elemento; 2x2: `a*d - b*c` con las cuentas; 3x3 y 4x4: desarrollo por cofactores por la **fila o columna con más ceros** (los ceros anulan su término y su menor no hace falta), con cada menor, el signo `(-1)^(i+j)` de cada cofactor y la suma de los productos. En una 4x4, cada menor 3x3 se desarrolla en sus propios pasos, con otras letras (`b_ij`, `N_ij`, `D_ij`) para no confundirlo con la matriz `A`. Hasta 4x4 con pasos; mayores, el valor de SymPy con una nota. Se exporta como `|A| = valor`. |

> Atajo inteligente: si en la entrada escribe **varias líneas que contienen `=`** y pulsa **Ctrl+Enter**, la calculadora detecta que es un sistema y lo resuelve por Gauss-Jordan automáticamente. Con **una sola línea con `=`, `<` o `>`**, la resuelve como ecuación o inecuación.

### Copiar y exportar resultados (menú **Resultado**, submenú **Copiar como**)

| Opción | Qué hace |
|---|---|
| **Copiar resultado** | Copia solo el resultado en una línea: `x = 6, y = 4`, `(x - 1)*exp(x) + C`… |
| **Copiar explicación completa** | Copia todo el informe paso a paso. |
| **Copiar como LaTeX** | Copia el planteamiento y el resultado como en un libro: `\int x e^{x}\, dx = \left(x - 1\right) e^{x} + C`. |
| **Copiar como MathML** | Lo mismo en MathML (XML válido), para pegarlo en editores de ecuaciones o páginas web. |
| **Exportar a archivo** | Guarda el resultado en el formato elegido en el diálogo *Guardar*. |

Formatos de exportación:

- **HTML con fórmulas MathML** (recomendado): incluye fórmulas estructuradas y texto alternativo. La lectura y exploración efectivas con NVDA y MathCAT o con JAWS dependen de las versiones del lector, sus complementos y el navegador, y requieren validación manual. Las pruebas automáticas comprueban el XML y sus datos, sin demostrar esa compatibilidad.
- **Texto plano**: el informe tal cual.
- **Markdown**: con la fórmula en `$$…$$`, ideal para apuntes o GitHub.
- **Documento LaTeX**: listo para compilar con XeLaTeX o LuaLaTeX.
- **JSON**: datos estructurados (entrada, parámetros, resultado en texto/SymPy/LaTeX y explicación), con claves en inglés para que sea igual en todos los idiomas.

Tras copiar, un diálogo confirma lo que se copió, para que el lector de pantalla lo anuncie.

### Historial de operaciones (menú **Historial**)

Cada cálculo correcto se guarda en el historial (hasta 200 operaciones). El historial se conserva al cerrar la calculadora, en `%APPDATA%\CalculadoraAccesible\historial.json`, junto a la preferencia de idioma; el botón **Borrar todo** de la ventana del historial lo vacía también en disco.

- **Ver historial** (`Ctrl+H`): una lista con la operación más reciente primero, por ejemplo *"3. Integral indefinida: x*exp(x) → (x - 1)*exp(x) + C"*.
  - `Enter` (**Mostrar**): vuelve a mostrar la explicación completa, que pasa a ser el resultado actual y se puede copiar o exportar.
  - **Usar entrada** (`Alt+U`): copia la expresión al cuadro de entrada para modificarla y calcular de nuevo.
  - **Copiar resultado** (`Ctrl+C`, `Alt+P`) y **Exportar operación...** (`Alt+X`): copian o guardan en un archivo esa operación, sin cerrar el historial.
  - **Exportar todo el historial...** (`Alt+T`, o `Ctrl+Shift+E` desde la ventana principal): ver abajo.
  - `Suprimir` (**Eliminar**): elimina esa operación. **Borrar todo** vacía el historial (pide confirmación).
  - `Esc`: cierra la lista.
- **Exportar todo el historial** (`Ctrl+Shift+E`, o el botón de la ventana del historial): todas las operaciones en un solo documento, en cualquiera de los formatos de exportación. En HTML, cada operación es una sección con su fórmula MathML; si se calcularon en idiomas distintos, cada sección indica su idioma para que el lector de pantalla use la voz adecuada.

### Paso a paso o solo el resultado (menú **Resultado**)

**Resultado → Mostrar el paso a paso** (`Ctrl+Shift+P`, o en **Opciones e idioma**) elige cómo se muestra cada resultado:

- **Marcada** (por defecto): el resultado y la explicación completa, paso a paso.
- **Sin marcar**: solo el resultado, la operación y sus datos (entrada, variable, tendencia, orden). Las soluciones de un sistema y las filas de una matriz van una por línea:

  ```
  RESULTADO: x*(x*cos(x) + 2*sin(x))
  Operación: Derivada
  Entrada: x^2*sin(x)
  Variable: x
  ```

Al cambiar la opción, el resultado actual se vuelve a mostrar en el nuevo modo, así que se puede consultar el paso a paso de un resultado sin recalcularlo. El historial, la exportación y **Copiar explicación completa** conservan siempre la explicación completa. La elección se recuerda en `config.json`.

### Actualizaciones automáticas

Al abrirse, la calculadora instalada consulta la última versión publicada en GitHub. Si hay una más nueva, muestra sus novedades y ofrece **Actualizar ahora**, **Omitir esta versión** o **Más tarde**. Al actualizar, descarga el instalador con un diálogo de progreso (se puede cancelar), comprueba su tamaño y su resumen SHA-256, se cierra, lo instala en modo silencioso (Windows pide permiso de administrador) y se vuelve a abrir.

- Sin conexión, la comprobación al abrir no dice nada. **Ayuda → Buscar actualizaciones...** la hace en cualquier momento e informa del resultado.
- **Opciones → Buscar actualizaciones al iniciar** la desactiva. Una versión omitida no se vuelve a ofrecer al abrir, pero sí al buscar desde el menú.
- Al ejecutar el código fuente (`python main.py`) no se busca al abrir; desde el menú, se abre la página de la versión nueva en lugar de instalarla.

### Versión portable

`calculadora-accesible-portable-vX.Y.Z.zip` no se instala: se descomprime en una carpeta con permiso de escritura (Documentos, una memoria USB) y se abre `CalculadoraAccesible.exe`. El archivo `portable.txt` junto al ejecutable es lo que la hace portable (`nucleo/portable.py`): guarda `config.json` e `historial.json` en la carpeta `datos` de su lado, en lugar de `%APPDATA%\CalculadoraAccesible`.

También se actualiza sola, sin permiso de administrador: descarga el ZIP portable de la Release (con su SHA-256 obligatorio), valida cada entrada antes de extraerlo (rutas, nombres reservados, enlaces, tamaño) y prepara un script que, cuando la calculadora se cierra, hace una copia de seguridad, copia la versión nueva encima sin tocar `datos` y la abre con `--tras-actualizar`. Si en 90 segundos la versión nueva no confirma que arrancó (escribe un marcador unos segundos después de abrir la ventana), el script la cierra, restaura la anterior y la abre; al abrirse avisa y no vuelve a ofrecer esa versión al iniciar. Si la calculadora no llega a cerrarse, no se toca nada. El registro queda en `datos\actualizacion\actualizacion.log`.

### Idioma

El menú **Idioma / Language** cambia toda la calculadora entre **español** e **inglés**: menús, diálogos, explicaciones paso a paso, mensajes de error, ayuda (F1) y archivos exportados. La primera vez se elige según el idioma de Windows, y la elección se recuerda (en `%APPDATA%\CalculadoraAccesible\config.json`). En inglés también se acepta `infinity` como infinito.

---

## Accesibilidad

- **Solo teclado**: todas las funciones tienen menú con letra de acceso (`Alt`) y la mayoría tiene atajo directo.
- **Resultado primero**: en todas las operaciones, la primera línea es siempre `RESULTADO: …`, para no tener que escuchar todo el desarrollo.
- **Gestión del foco**: al calcular, el foco pasa al cuadro de resultados y el cursor vuelve al inicio, listo para leer con las flechas. Si hay un error, el foco vuelve a la entrada.
- **Texto plano estructurado**: secciones numeradas, viñetas y matrices fila por fila (`[ 1, 2 | 3 ]`), sin depender de imágenes ni de notación visual.
- **Diálogos de desambiguación**: si una expresión tiene varias variables (`x*y`), se pregunta respecto a cuál derivar o integrar en una lista navegable con flechas.
- **Ayuda integrada (F1)**: un manual pensado para lectores de pantalla se muestra en el cuadro de resultados.
- **La ventana nunca se congela**: los cálculos se ejecutan en un proceso aparte. Si uno tarda más de medio segundo, se abre el diálogo **"Calculando"** (NVDA lo anuncia), que muestra el tiempo transcurrido y tiene un botón **Cancelar** que detiene el cálculo de inmediato y libera el procesador.
- **Fórmulas fuera de la calculadora**: la exportación a HTML conserva MathML y texto alternativo; su lectura y exploración con un lector de pantalla deben verificarse manualmente en el navegador utilizado.
- **Ejecutable sin consola**: la versión compilada no abre una ventana de consola que interfiera con NVDA.

---

## Atajos de teclado

| Atajo | Acción |
|---|---|
| `Ctrl+Enter` | Evaluar (o resolver la ecuación si hay una línea con `=`, `<` o `>`, o el sistema si hay varias líneas con `=`) |
| `Ctrl+S` | Simplificar |
| `Ctrl+F` | Factorizar |
| `Ctrl+D` | Derivar |
| `Ctrl+Shift+D` | Derivada de orden N |
| `Ctrl+I` | Integrar |
| `Ctrl+Shift+I` | Integral definida |
| `Ctrl+L` | Límite |
| `Ctrl+T` | Recta tangente y normal |
| `Ctrl+Shift+X` | Extremos e intervalos de crecimiento |
| `Ctrl+Shift+T` | Polinomio de Taylor |
| `Ctrl+J` | Derivada implícita |
| `Ctrl+Shift+R` | Ecuación diferencial |
| `Ctrl+R` | Resolver ecuación o inecuación |
| `Ctrl+G` | Resolver sistema por Gauss-Jordan |
| `Ctrl+M` | Matriz inversa por cofactores |
| `Ctrl+K` | Determinante por cofactores |
| `Ctrl+Retroceso` | Borrar entrada y resultados |
| `Ctrl+Shift+C` | Copiar el resultado |
| `Ctrl+Shift+A` | Copiar la explicación completa |
| `Ctrl+Shift+L` | Copiar el resultado en LaTeX |
| `Ctrl+Shift+M` | Copiar el resultado en MathML |
| `Ctrl+E` | Exportar el resultado a un archivo |
| `Ctrl+H` | Ver el historial de operaciones |
| `Ctrl+Shift+E` | Exportar todo el historial |
| `Ctrl+Shift+P` | Mostrar u ocultar el paso a paso |
| `Ctrl+N` | Nuevo cálculo guiado |
| `Ctrl+,` | Opciones e idioma |
| `F6` / `Esc` | Pasar entre la entrada y los resultados / desde Resultados, volver a la entrada |
| `F1` | Ayuda (en **Ayuda → Lista de atajos de teclado**, todos los atajos con su menú) |
| `Alt` | Barra de menús: **Calcular** (Evaluar, Nuevo cálculo guiado, un submenú por categoría, Opciones e idioma y Salir), **Resultado**, **Historial** y **Ayuda** |
| `Alt+E` / `Alt+R` | Ir al cuadro de entrada / de resultados |

---

## Cómo escribir expresiones

| Concepto | Sintaxis | Ejemplo |
|---|---|---|
| Multiplicación | `*`, o el número pegado a una letra o paréntesis | `3*x^2`, `2x`, `3sin(x)`, `2(x+1)` |
| Potencia | `^` o `**` | `x^3`, `x**3`, `sin^2(x)` |
| Raíz cuadrada | `sqrt()` | `sqrt(x+1)` |
| Trigonométricas | `sin`, `cos`, `tan`, `asin`, … | `sin(2*x)` |
| Logaritmo natural | `ln()` o `log()` | `ln(x)` |
| Logaritmo base 10 | `log10()` | `log10(100)` |
| Valor absoluto | `abs()` | `abs(x)/x` |
| Constantes | `pi`, `e` | `e^(2*x)` |
| Infinito | `oo`, `inf` o `infinito` (en la tendencia de un límite también `∞`) | límite hacia `oo` o `-oo` |

- **Entre una variable y una función use siempre `*`**: `x*sin(x)`. Si escribe `xsin(x)` o se olvida los paréntesis (`sinx`), la calculadora da un error con la corrección sugerida ("¿Quiso decir x*sin(x)?").
- Las variables se tratan como **números reales**: por ejemplo, la derivada de `abs(x)` es `sign(x)` y `sqrt(x^2)` se simplifica a `Abs(x)`.
- La entrada **no distingue mayúsculas de minúsculas** (todo se convierte a minúsculas).
- Los paréntesis deben estar balanceados.
- **Límites laterales**: en el diálogo *Tendencia*, escriba el punto seguido de `+` o `-` (`0+`, `4-`).
- **Matrices** para la inversa: una fila por línea, con números separados por espacios o comas, o bien en formato `[[1,2],[3,4]]` o `Matrix([[1,2],[3,4]])`. Se aceptan fracciones y raíces (`1/2`, `sqrt(2)`).

---

## Ejemplos de uso

**Derivar**: escriba `x^2*sin(x)` y pulse `Ctrl+D`.
```
RESULTADO: x*(x*cos(x) + 2*sin(x))
==============================
OPERACIÓN: DERIVADA
...
Estrategia Principal: Regla del Producto
...
PASO A PASO:
1. Regla del producto en x^2*sin(x).
   Regla: la derivada de u*v es u'*v + u*v': se deriva un factor cada vez, dejando el otro igual, y se suman.
   En este caso: u = x^2 y v = sin(x).
2. Regla de la potencia en x^2 (u del producto).
   Regla: la derivada de x^n es n*x^(n-1): el exponente baja multiplicando y se le resta 1.
   En este caso: la base es x y el exponente n es 2.
   Sustituimos n = 2: 2*x^(2 - 1).
   Restamos 1 al exponente: 2 - 1 = 1.
   Queda: 2*x
...
```

**Integral definida**: escriba `exp(-x)`, pulse `Ctrl+Shift+I`, límite inferior `0`, superior `oo`.
```
RESULTADO: 1
...
Estrategia Principal: Integral impropia
Diagnóstico: La integral impropia converge.
...
   [Fórmula]: lim x→oo F(x) − F(0) = 0 − (-1) = 1
```

**Límite**: escriba `(sqrt(1+x)-1)/x`, pulse `Ctrl+L`, variable `x`, tendencia `0`. Resultado: `1/2`.

**Recta tangente y normal**: escriba `x^3 - 2*x`, pulse `Ctrl+T`, punto `1`. Resultado: tangente `y = x - 2`, normal `y = -x`.

**Extremos y crecimiento**: escriba `x^3 - 3*x` y pulse `Ctrl+Shift+X`. Resultado: máximo local en `x = -1` (`f(-1) = 2`), mínimo local en `x = 1` (`f(1) = -2`), creciente en `(-∞, -1) ∪ (1, ∞)` y decreciente en `(-1, 1)`.

**Polinomio de Taylor**: escriba `exp(x)`, pulse `Ctrl+Shift+T`, orden `3`, punto `0`. Resultado: `P_3(x) = 1 + x + x^2/2 + x^3/6`.

**Derivada implícita**: escriba `x^3 + y^3 = 6*x*y` y pulse `Ctrl+J`. Resultado: `dy/dx = (2*y - x^2)/(y^2 - 2*x)`.

**Ecuación diferencial**: escriba `y' = 2*x*y, y(0) = 3` y pulse `Ctrl+Shift+R`. Resultado: `y = 3*exp(x^2)`, con la separación de variables, las dos integrales, el despeje de `y` y el valor de `C`.

**Inecuación**: escriba `x^2 - 4 <= 0` y pulse `Ctrl+R`. Resultado: `-2 <= x <= 2, es decir, [-2, 2]`, con los puntos críticos y la tabla de signos:
```
Intervalo (-2, 2): probamos con x = 0.
   x + 2 = 0 + 2 = 2: positivo.
   x - 2 = 0 - 2 = -2: negativo.
   Producto de signos: (+)*(-) = -. El polinomio es negativo: cumple x^2 - 4 <= 0.
```

**Sistema de ecuaciones**: escriba en dos líneas y pulse `Ctrl+Enter`:
```
x + y = 10
x - y = 2
```
Resultado: `x = 6`, `y = 4`, con cada operación de fila explicada.

**Determinante**: escriba la matriz (`2 0 1`, `1 3 2`, `1 0 4`, una fila por línea) y pulse `Ctrl+K`. Resultado: `det(A) = 21`, desarrollado por la columna 2, que tiene dos ceros.

**Matriz inversa**: escriba y pulse `Ctrl+M`:
```
1 2
3 4
```

---

## Instalación y ejecución

Requisitos: **Python 3.12** (probado con 3.12.10) en Windows.

```bash
git clone <url-del-repositorio>
cd calculadora_accesible
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

Dependencias (con versión fija en `requirements.txt`): `wxPython` 4.2.2, `sympy` 1.13.3 y `mpmath` 1.3.0. Para desarrollar (pruebas y compilación): `pip install -r requirements-dev.txt`.

---

## Compilar el ejecutable e instalador

Requisitos: las dependencias de desarrollo (`pip install -r requirements-dev.txt`, incluye cx_Freeze) y, para el instalador, [Inno Setup 6](https://jrsoftware.org/isinfo.php).

```bash
python compilar.py
```

Un solo comando hace todo y se detiene en el primer fallo:

1. Ejecuta las pruebas.
2. Compila el ejecutable con **cx_Freeze** en `build\CalculadoraAccesible\` (unos 77 MB).
3. **Verifica el ejecutable compilado**: lo ejecuta con `--autoprueba`, que calcula un caso de cada motor sin abrir la ventana. Así se detecta si al empaquetado le falta algún módulo.
4. Genera el instalador en español con **Inno Setup**: `Output\setup-calculadora-accesible-v<versión>.exe` (unos 36 MB).
5. Genera la **versión portable**: `Output\calculadora-accesible-portable-v<versión>.zip`, la misma carpeta compilada con `portable.txt` (el instalador no lo lleva).

Opciones: `--sin-pruebas`, `--sin-instalador`, `--sin-portable` y `--salida CARPETA`.

La versión se define **solo** en `_version.py`; el título de la ventana, el ejecutable y el instalador la toman de ahí. Los detalles están en [`docs/guia_compilacion.txt`](docs/guia_compilacion.txt).

---

## Publicar una versión (actualizaciones automáticas)

Las calculadoras instaladas buscan la versión nueva en las **Releases** de GitHub (`releases/latest` del repositorio, que debe ser **público**: la consulta y la descarga se hacen sin credenciales). Para publicar:

1. Suba la versión en `_version.py`, documente los cambios en `CHANGELOG.md` y ejecute `python compilar.py`.
2. Cree en GitHub una Release con la etiqueta **`vX.Y.Z`** (la misma versión) y **adjunte el instalador** `Output\setup-calculadora-accesible-vX.Y.Z.exe` y **el ZIP portable** `Output\calculadora-accesible-portable-vX.Y.Z.zip` con esos nombres exactos (la instalada busca el primero y la portable, el segundo). La descripción de la Release es lo que se muestra como "Novedades".
3. No la marque como *pre-release* ni la deje como borrador: GitHub no las devuelve como la última versión, así que nadie las recibiría.

GitHub publica el resumen SHA-256 de cada archivo adjunto, y la calculadora rechaza un instalador que no coincida. El instalador recibe `/SILENT /SUPPRESSMSGBOXES /NORESTART /CLOSEAPPLICATIONS /ACTUALIZAR=1`; con `/ACTUALIZAR=1`, `setup_script.iss` vuelve a abrir la calculadora al terminar.

Las versiones anteriores a la que incluye el actualizador no se actualizan solas: hay que instalar esa versión a mano una vez.

---

## Arquitectura

En la raíz solo quedan el punto de entrada, la versión y las herramientas de compilación; el código está en paquetes:

```
main.py                         Interfaz wxPython (ventana, menús, atajos, diálogos)
  │
├── interfaz/                   Ventanas y diálogos que usa main.py
│   ├── interfaz_guiada.py      Modo guiado: formularios nativos que solo recogen los datos
│   ├── formularios_guiados.py  Definición de los formularios y sus argumentos (sin controles)
│   ├── dialogos_constructores.py   Diálogo de los constructores y su inserción en un cuadro de texto
│   ├── constructores_matematicos.py   Construcción y validación de expresiones (sin wxPython)
│   ├── herramientas_matematicas.py    Catálogo, diálogo de funciones y menú contextual de los editores
│   ├── catalogo_matematico.py  Funciones que acepta el parser, por categorías (sin wx)
│   └── ventana_historial.py    Diálogo accesible del historial
│
├── nucleo/                     Servicios comunes, sin interfaz
│   ├── proceso_calculo.py      Proceso de cálculo aparte (multiprocessing): se detiene al cancelar
│   ├── serializacion.py        pickle de objetos SymPy sin evaluar (historial y proceso de cálculo);
│   │                           lee también los historiales de las versiones 1.3 a 1.7
│   ├── puente.py               Fachada: CoreMatematico orquesta los motores y devuelve
│   │                           ResultadoOperacion (texto + valor SymPy + planteamiento);
│   │                           REGISTRO: las operaciones, sus menús, atajos y datos
│   ├── parser_matematico.py    ParserMatematico: parser único compartido (SymPy parse_expr)
│   ├── dominios.py             Dominio real y restricciones de los denominadores
│   ├── exportar.py             Copiar/exportar (un resultado o el historial): texto, Markdown,
│   │                           LaTeX, HTML+MathML, JSON
│   ├── historial.py            Historial de operaciones y su archivo (modelo, sin interfaz)
│   ├── configuracion.py        Preferencias del usuario (config.json): idioma, paso a paso, actualizaciones
│   ├── actualizador.py         Busca, descarga (verificando SHA-256) e instala la versión nueva
│   ├── portable.py             Versión portable: datos junto al .exe y actualización con el ZIP
│   ├── i18n.py                 Traducción: tr(), N_(), idioma guardado y detectado
│   └── autoprueba.py           Prueba del núcleo para el ejecutable compilado (--autoprueba)
│
├── aritmetica/
│   ├── aritmetica.py           Evaluar / Simplificar / Factorizar
│   └── pasos_aritmetica.py     Su paso a paso (jerarquía de operaciones, desarrollar, factorizar)
├── algebra/
│   ├── gauss_logic.py          Gauss-Jordan paso a paso
│   ├── matrix_logic.py         Inversa por cofactores
│   └── classic_systems.py      Sustitución, igualación, reducción (2x2)
└── calculo/
    ├── calculo.py              Derivadas, derivada N, integrales
    ├── derivadas.py            Explicación de las derivadas, regla a regla
    ├── integrales.py           Explicación de las integrales (árbol de reglas de SymPy)
    ├── pasos.py                PasoCalculo y su texto (Regla, En este caso, cuentas, Queda)
    ├── router.py               Enrutador de estrategias de límites
    └── lim_estrategias/        Estrategias didácticas (patrón Strategy)
        ├── _base.py
        ├── simplificacion.py
        ├── trigonometria.py
        ├── racionalizacion.py
        ├── continuidad.py
        └── infinito.py

locales/                es.json y en.json (textos de cada idioma), ayuda_es.txt / ayuda_en.txt
docs/                   AUDITORIA.md, ACCESIBILIDAD_GUIADA.md y guia_compilacion.txt
                        (lo pendiente se sigue en las issues de GitHub)
catalogos.py            Sincroniza locales/es.json con los textos del código
_version.py             Versión de la aplicación (única fuente)
compilar.py             Pruebas + ejecutable + autoprueba + instalador + ZIP portable
setup.py                Configuración de cx_Freeze
setup_script.iss        Instalador (Inno Setup)
tests/                  Suite de pytest (+ verificar_ui.py, prueba manual de la interfaz,
                        y tests_limites.py, banco de casos de límites)
```

Los paquetes `aritmetica/`, `interfaz/` y `nucleo/` tienen un `__init__.py` vacío a propósito: así importar uno de sus módulos (`from nucleo.puente import CoreMatematico`) no carga los demás ni crea importaciones circulares.

Principios de diseño:

- **Inyección de dependencias**: todos los motores reciben el mismo `ParserMatematico`, así que la sintaxis es la misma en todo el programa.
- **DTOs inmutables** (`@dataclass(frozen=True)`): cada motor devuelve un objeto de resultado (`ResultadoAritmetica`, `ResultadoCalculo`, `ResultadoGauss`, …) y un método `renderizar` lo convierte en texto accesible. La lógica matemática y la presentación están separadas.
- **"La verdad la da SymPy"**: el resultado final siempre se calcula con SymPy; la explicación pedagógica se añade aparte y solo se muestra un patrón (por ejemplo, "diferencia de cuadrados") cuando se puede verificar.
- **Patrón Strategy en límites**: cada técnica implementa `puede_resolver()` y `resolver()`. El enrutador las prueba en orden y la primera que llega a una conclusión gana.
- **Traducción**: el código está escrito en español, y cada texto visible pasa por `tr("…")`, que busca su texto en `locales/<idioma>.json` (también en español: `es.json`, para cambiar la redacción sin tocar el código). Los textos que además funcionan como identificadores (nombres de estrategia que se comparan en el código) se marcan con `N_("…")` y se traducen solo al mostrarlos.
- **Resultado estructurado**: la interfaz trabaja con `ResultadoOperacion` (texto, valor SymPy, planteamiento sin evaluar y `es_error`), lo que permite exportar `planteamiento = resultado` y detectar errores sin mirar el texto.
- **Registro de operaciones**: cada operación se declara una sola vez en `puente.REGISTRO`. La interfaz construye con él, por categorías del cálculo guiado, los submenús de **Calcular** y decide si cada operación se calcula directamente o abre su formulario guiado; el historial y la exportación toman de él el nombre visible.

---

## Añadir una operación

1. **Motor**: el cálculo y su explicación, en el módulo que corresponda (`calculo/`, `algebra/`, `aritmetica/`) o en uno nuevo.
2. **`nucleo/puente.py`**: un método de `CoreMatematico` que devuelva un `ResultadoOperacion` con la clave de la operación y, si se puede, el `planteamiento` sin evaluar (por ejemplo `Integral(f, (x, a, b))`), para exportarlo como en un libro.
3. **`puente.REGISTRO`**: una entrada `Operacion(...)` con la clave, el nombre, el método, los datos que se piden, la descripción ("Calculando …"), el menú, la etiqueta y el atajo. Su posición en la lista es su posición en el menú.
   - Los **datos** (`expresion`, `lineas`, `expresion_variable`, `variable_limites`, `variable_punto`, `variable_orden_punto`, `variable_orden` o `variable_tendencia`) deciden qué pasa al elegirla en el menú o con su atajo (`CalculadoraAccesible.calculo_directo` en `main.py`): con la entrada escrita y sin datos que pedir se calcula directamente; si falta alguno, se abre su formulario guiado con la entrada en el primer campo.
   - **Formulario guiado**: un `FormularioGuiado` en `interfaz/formularios_guiados.py` con sus campos (en el orden de los argumentos del método) y su categoría. Si necesita un diálogo propio (como las EDO, los sistemas o las matrices), va en `interfaz/dialogos_guiados_avanzados.py`, y `precarga()` dice cómo se rellena con la entrada.
4. **Traducción y ayuda**: `python -X utf8 catalogos.py` añade los textos nuevos a `locales/es.json`; su traducción va en `locales/en.json`; y una sección en `locales/ayuda_es.txt` y `locales/ayuda_en.txt`.
5. **Pruebas**: las del motor; un ejemplo en `EJEMPLOS` de `tests/test_registro.py` (comprueba que el método existe, que el resultado lleva su clave y que los atajos no se repiten); un caso en `paso11` de `tests/verificar_ui.py`; y, si el planteamiento es un objeto SymPy nuevo, que se guarde y recupere tal cual en `tests/test_historial.py`. Si usa partes de SymPy que aún no se usaban, un caso en `nucleo/autoprueba.py` comprueba que el ejecutable las incluye.

---

## Editar los textos en español

Todos los textos que muestra la calculadora en español (menús, diálogos, explicaciones paso a paso y mensajes de error) están en **`locales/es.json`**, así que se pueden corregir o mejorar sin tocar el código:

```json
"RESULTADO: {valor}": "RESULTADO: {valor}",
```

- La **clave** (a la izquierda) es el texto tal como está en el código: no se cambia. Se edita solo el **valor** (a la derecha).
- Los **marcadores** entre llaves (`{valor}`) se rellenan al mostrar el texto: hay que conservarlos con el mismo nombre. Si uno queda mal escrito, se muestra el texto del código en lugar de fallar, y `tests/test_i18n.py` lo detecta.
- Si `es.json` falta o tiene un error de formato JSON, la calculadora usa los textos del código.
- En la calculadora instalada, el archivo está en `C:\Program Files\Calculadora Accesible\locales\es.json` (editarlo ahí requiere permisos de administrador, y una actualización lo reemplaza por el del instalador). Lo habitual es editarlo en el repositorio y publicar una versión.
- La ayuda (F1) está aparte, en `locales/ayuda_es.txt`.

Al añadir un texto nuevo en el código (`tr("…")` o `N_("…")`), ejecute `python -X utf8 catalogos.py`: añade a `es.json` los textos nuevos (con el mismo texto del código, listo para editar), quita los que ya no se usan, no toca lo ya editado e informa de las traducciones que faltan en `en.json`.

Las pruebas, `tests/verificar_ui.py` y la autoprueba del ejecutable comparan con los textos **del código**, no con los de `es.json` (activan la variable de entorno `CALCULADORA_TEXTOS_ORIGEN=1`), para que editar la redacción no las haga fallar.

---

## Traducir a otro idioma

1. Copie `locales/en.json` como `locales/<código>.json` (por ejemplo `fr.json`) y traduzca los **valores**. Las claves son el texto del código (en español) y no se modifican; los marcadores entre llaves (`{variable}`) deben conservarse.
2. Cree `locales/ayuda_<código>.txt` con la ayuda (F1) traducida.
3. Añada el idioma a `IDIOMAS` en `nucleo/i18n.py` (y, si quiere que se elija automáticamente, ajuste `detectar_idioma_sistema()`). No hace falta nada más para los botones propios de wxWidgets (Aceptar/Cancelar): la calculadora busca el idioma de wx por su código y `setup.py` incluye en el ejecutable el catálogo de wxWidgets de cada idioma de `IDIOMAS`.
4. Ejecute las pruebas: `tests/test_i18n.py` comprueba que el catálogo cubra **todos** los textos del programa, que los marcadores coincidan y que wxWidgets conozca el idioma y traiga su catálogo.

---

## Pruebas

El proyecto tiene una suite de **pytest** en `tests/` (más de 1900 pruebas, unos 15 segundos) que cubre el parser, todos los motores, la exportación, la traducción (cada texto del programa tiene traducción, y los resultados en inglés no dejan texto en español) y la detección de errores en la interfaz (sin abrir ventanas).

```bash
pip install -r requirements-dev.txt
python -X utf8 -m pytest tests
```

`tests_limites.py` es además un script de auditoría independiente con 65 casos de límites (trigonométricos, racionalización, infinito y fallback). Para cada caso comprueba el **valor** y la **estrategia** usada, e imprime un informe detallado:

```bash
python -X utf8 tests_limites.py
```

Para verificar la interfaz (abre la ventana real unos segundos y comprueba el cálculo en segundo plano, que cancelar detiene el proceso de cálculo, los menús, copiar, exportar, el historial, el cambio de idioma y la ayuda):

```bash
python -X utf8 tests/verificar_ui.py
```

Estado actual: todas las pruebas pasan y la auditoría da 65/65.

Los cambios del proyecto se documentan en [`CHANGELOG.md`](CHANGELOG.md).

---

## Limitaciones conocidas

- Los métodos clásicos (sustitución, igualación, reducción) solo admiten sistemas 2×2. Para otros tamaños, use Gauss-Jordan.
- La inversa por cofactores está limitada a 4×4 (para matrices mayores, use Gauss-Jordan).

---

## Licencia

Distribuido bajo la licencia **MIT**. Ver [`LICENSE`](LICENSE).
