# Comprobación manual: interfaz guiada, constructores y operaciones básicas

Según la validación manual comunicada por el usuario, el prototipo 6.5A permitió resolver ecuaciones, derivar y calcular límites con NVDA, y el foco llegó al resultado desde la primera línea. Se conserva ese flujo. Esa comprobación no valida los nuevos constructores, los cinco formularios básicos ni certifica JAWS.

Las pruebas automáticas verifican el esquema de campos y argumentos, construcción, validación, despacho y edición. También abren diálogos modales nativos para comprobar campos, foco inicial, botones, aceptación, cancelación, inserción y retorno al editor en las ocho operaciones. La recuperación y el cálculo tras corregir se verifican con el proceso matemático real, incluidos los errores en los límites de integración. No certifican anuncios de lectores de pantalla ni la interacción real con teclado y ratón. Ejecutar las comprobaciones pendientes en Windows con NVDA y JAWS, en español e inglés, y registrar versión del lector, resultado e incidencias.

- Abrir «Nuevo cálculo guiado» desde el botón y desde Operaciones usando teclado. Recorrer las ocho opciones con flechas y comprobar que se anuncian nombre y descripción: ecuación, derivada, límite, evaluar, simplificar, factorizar, integral indefinida e integral definida.
- Abrir cada formulario: el foco inicial debe estar en ecuación, función o expresión matemática. Recorrer con Tab y Mayús+Tab; comprobar etiquetas, nombres, orden, selector de dirección y botones sin utilizar ratón. En la integral definida, después de la función y los constructores deben aparecer variable de integración, límite inferior, límite superior y botones.
- En cada operación, abrir Fracción, Raíz cuadrada y Potencia con Tab y Enter/Espacio y con ratón. Comprobar el título anunciado, las etiquetas, el foco en el primer campo y el orden de Tab/Mayús+Tab: operandos, Aceptar, Cancelar. Enter desde los campos debe aceptar y Escape debe cancelar. Probar también el botón Cancelar y el cierre de la ventana.
- En Fracción, escribir numerador `x+1` y denominador `x-2`. En Potencia, usar base `x+1` y exponente sugerido `2`; probar después `1/2` y `a+1`. En Raíz cuadrada, escribir `x+4`. Comprobar con flechas que las expresiones insertadas conservan los paréntesis, sin exigir que el usuario escriba la sintaxis generada.
- Insertar al principio, en medio, al final y sobre una selección. El texto seleccionado debe aparecer inicialmente como numerador, base o radicando. Al aceptar, solo se sustituye ese rango; el foco vuelve al editor y el cursor queda inmediatamente después de lo insertado. Probar selecciones en ambos sentidos y edición con teclado y ratón.
- Cancelar o pulsar Escape tras cambiar los campos del constructor. Comprobar que texto, selección y posición del cursor del editor siguen intactos, y que el foco vuelve a él. Paréntesis abre el constructor compartido y deja el cursor después de la expresión.
- Dejar vacío cada operando: debe anunciarse un mensaje específico y volver el foco a ese campo. Probar denominadores `0`, `2-2`, `x-x` y `sin(x)^2+cos(x)^2-1`: se rechazan por ser exactamente cero. `x-2` y `1e-100` deben aceptarse. Probar `x+`, `xsin(x)` y una lista: el formulario debe permanecer abierto con el foco en el campo que requiere corrección.
- Introducir un radicando negativo y confirmar que el constructor no calcula la raíz ni impone su dominio: ese análisis corresponde al motor al calcular. Cancelar mientras se valida y comprobar que una respuesta tardía no inserta nada ni vuelve a abrir el diálogo.
- Resolver `2*x + 3 = 7`; derivar `x^2 + 3*x` respecto de `x`; calcular `sin(x)/x` en `0`. No deben aparecer preguntas adicionales por los mismos datos. Comprobar historial y exportación de los resultados.
- Evaluar `2+3*4` (14), simplificar `(x^2-1)/(x-1)` y factorizar `x^2-9`. Comprobar los constructores desde cada nuevo formulario y la lectura de los ejemplos. La simplificación debe conservar la restricción original `x != 1` que informa el núcleo.
- Integrar `2*x` respecto de `x` y después la constante `5` respecto de `t`. Debe aparecer la constante de integración y no debe volver a preguntarse la variable. Integrar `x` respecto de `x`, desde `0` hasta `2` (2), e invertir los límites (−2). Comprobar historial y exportaciones, incluida la variable y ambos límites.
- Vaciar cada campo de los cinco formularios nuevos: el aviso debe conservar el formulario y devolver el foco al campo obligatorio. Probar una función mal formada en cada uno y un límite inferior o superior como `(`. Tras el error del motor deben recuperarse todos los campos, sin normalizar ni borrar su texto y sin otro selector de operación. Corregir solo el dato incorrecto y pulsar Calcular; el foco debe llegar a la primera línea del resultado. Repetir cancelando el formulario recuperado, sin reenvíos automáticos.
- Calcular la integral de `1/x^2`, desde `-1` hasta `1`: la divergencia debe mostrarse como respuesta matemática, sin abrir el formulario por un supuesto error de entrada. Los resultados no concluyentes se distinguen de errores mediante el estado del núcleo, no por palabras del texto.
- Introducir `2*x+3` como ecuación: tras el aviso, el mismo formulario debe seguir abierto con la entrada intacta y el foco en ella. Probar también `x+=1`, una función mal formada y un límite con datos incorrectos: tras el error del motor deben recuperarse operación, expresión, variable, tendencia y dirección, sin volver al selector ni iniciar otro cálculo. Corregir y pulsar Calcular; comprobar el foco en la primera línea de resultados. Repetir cancelando voluntariamente el formulario recuperado y cancelando un cálculo en curso: no debe haber reenvíos ni reaperturas tardías. `x^2=-1` debe mostrarse como una respuesta sin soluciones reales, sin tratarla como un error de entrada.
- Calcular `1/x` en `0` con las tres direcciones. Introducir `0+` en tendencia: debe pedir corregir el valor sin cerrar el formulario. Para infinito, usar Bilateral; el núcleo determina el sentido por el signo del infinito.
- Dejar cada campo obligatorio vacío y pulsar Calcular: comprobar un único aviso y foco en el campo correspondiente. Introducir `xsin(x)` y comprobar que se conserva el mensaje del parser.
- Pulsar Enter desde los campos del formulario de la operación: debe calcular. En los botones de los constructores, Enter debe abrir el constructor correspondiente. Escape, Cancelar y cierre del formulario de la operación deben cancelar sin iniciar cálculo. Al salir debe restaurarse el foco al control de origen; tras calcular, comprobar que el foco sigue llegando a los resultados en su primera línea.
- Iniciar un cálculo lento y cancelarlo en el diálogo de progreso existente; comprobar que se puede hacer otro cálculo. Intentar abrir el modo guiado mientras se calcula y comprobar el aviso de operación en curso.
- Verificar editor libre, Ctrl+Enter, Ctrl+Retroceso, Ctrl+D, Ctrl+L, Ctrl+R, ayuda, preferencias, historial y exportación.
- Comprobar que no hay anuncios repetitivos durante la edición ni texto cortado con escalado de pantalla de 150 % y 200 %.

Los constructores usan el parser existente para comprobar los operandos y generan expresiones agrupadas. La comprobación exacta de cero en el denominador usa una copia simbólica y no sustituye la entrada por su simplificación. La validación se ejecuta en un hilo; al cancelar se ignora cualquier respuesta tardía. Los cálculos mantienen su proceso separado y su mecanismo de cancelación. No se interpreta lenguaje natural ni se modifica la presentación de resultados. Las operaciones siguen el alcance del motor existente.


## Entrega B.1: catálogo y menú contextual

El catálogo explícito incluye sin, cos, tan, cot, sec, csc; asin, acos, atan, acot; sinh, cosh, tanh, coth, asinh, acosh, atanh; log, log10, exp; abs, heaviside y dirac. Los nombres visibles están traducidos; las representaciones canónicas se mantienen en ambos idiomas. No se añaden funciones al parser ni se calcula la función en el constructor. La validación del argumento reutiliza el parser existente; sus propias normalizaciones siguen siendo las mismas. Las trigonométricas usan radianes y las inversas devuelven radianes. No hay modo de grados ni validación adicional de dominios.

El botón «Insertar expresión...» abre un diálogo nativo con seis categorías: estructuras matemáticas, trigonométricas, trigonométricas inversas, hiperbólicas, logaritmos y exponenciales, y otras funciones. La lista «Función o estructura» muestra solo las opciones de la categoría seleccionada. Las constantes pi, e e infinito siguen disponibles en su submenú contextual. El diálogo de función permite cambiar categoría y función con controles nativos etiquetados; conserva el argumento al cambiar de categoría. Los accesos rápidos y los submenús comparten el mismo despacho y la misma inserción mediante Replace en el rango original. Paréntesis tiene ahora un constructor validado. Solo se instalan menús en controles editables, incluidos los argumentos de constructores; los resultados siguen siendo de solo lectura.

El menú utiliza EVT_CONTEXT_MENU de wxPython para Aplicaciones, Shift+F10 y clic derecho en Windows, sin interceptar eventos de teclas ni modificar la selección al abrirlo. Incluye Deshacer, Rehacer (habilitados según el control), Cortar, Copiar, Pegar, Eliminar y Seleccionar todo. El historial concreto de deshacer depende del control nativo. Las pruebas automáticas envían eventos de contexto con posición de teclado y ratón y comprueban selección y cursor; no simulan físicamente las teclas ni certifican los anuncios del lector.

Pruebas manuales pendientes en Windows, con NVDA y JAWS y en ambos idiomas:

- Abrir el menú con Aplicaciones, Shift+F10 y clic derecho desde el editor libre, los ocho formularios y los argumentos de constructores. Repetir con selección hacia delante y hacia atrás; abrir y cerrar con Escape debe conservar texto, selección y cursor.
- Recorrer los siete submenús con flechas y comprobar sus nombres y los estados habilitados de las acciones nativas. Probar cortar, copiar, pegar, eliminar, seleccionar todo, deshacer y rehacer, también con sus atajos habituales.
- Abrir «Insertar expresión...» y las funciones desde el menú. Recorrer categoría, función, argumento, Aceptar y Cancelar con Tab y Shift+Tab; cambiar categoría y función con flechas. Verificar la lectura de nombres y descripciones, la convención de radianes, Enter y Escape y ausencia de anuncios duplicados.
- Seleccionar x^2+1 e insertar Seno, Logaritmo base 10 y Exponencial. Verificar que solo se sustituye el rango original, el foco vuelve al editor y el cursor queda después. Repetir sin selección, al principio y al final, y cancelando ambos niveles del catálogo.
- Provocar un argumento vacío, x+ o una lista; comprobar un único aviso, texto conservado y foco en el argumento. Corregir y aceptar; cancelar durante la validación. Comprobar que no se inserta una respuesta tardía.
- Probar español e inglés tras cambiar el idioma; comprobar el nombre del botón visible del editor libre. Revisar escalado de 150 % y 200 %, orden de Tab y descripciones completas. Repetir cálculos, recuperación tras errores, historial, exportaciones y cancelación; el foco tras calcular debe seguir en la primera línea del resultado.

Registrar lector y versión, versión de Windows, idioma, fecha, resultado e incidencias. Estas comprobaciones siguen pendientes; los eventos automatizados no equivalen a una certificación de accesibilidad.


### Ajuste final B.1: navegación del catálogo por categorías

«Insertar expresión...» reutiliza el selector de funciones, los metadatos de categorías y el filtrado del catálogo existente; no contiene otra lista de las 23 funciones. Al cambiar de categoría se selecciona la primera opción de esa categoría, se actualiza la descripción y se conservan el texto y la selección del argumento, sin mover el foco. El orden nativo de Tab y Shift+Tab es Categoría, Función o estructura, Argumento, Aceptar y Cancelar. Las flechas navegan por los controles nativos. Enter confirma y Escape cancela.

Para una función, Aceptar valida el argumento mediante el mismo constructor asíncrono e inserta la expresión. Para una estructura, Aceptar abre el constructor existente con el argumento como primer dato, permitiendo completar el denominador o exponente cuando corresponde. Cancelar ese constructor mantiene abierto el catálogo y conserva su argumento; cancelar el catálogo deja intactos el texto y la selección del editor. La inserción final conserva el adaptador de foco y cursor. No se cambian los botones rápidos ni el menú contextual.

Las pruebas automáticas verifican las seis categorías, el filtrado de las 23 funciones, etiquetas en español e inglés, el recorrido de Tab/Shift+Tab, la ausencia de cambios de foco al cambiar de categoría, la conservación del argumento y su selección, la inserción y la cancelación con retorno al editor. Sigue pendiente comprobar con NVDA y JAWS reales, en ambos idiomas, la lectura del nuevo selector y sus descripciones, navegación por flechas, Enter/Escape, ratón y escalado de pantalla. Los eventos automatizados no certifican los lectores de pantalla.

## Entrega C: cálculo avanzado

Se añaden cinco opciones al selector compartido: derivada de orden N, recta tangente y normal, extremos y crecimiento, polinomio de Taylor y derivada implícita. Reutilizan el diálogo declarativo, los controles nativos, los constructores y las categorías del catálogo B.1. Los ocho formularios anteriores conservan su orden.

El orden se convierte a entero antes del envío: derivadas desde 1, sin máximo impuesto por la interfaz; Taylor desde 0 hasta el máximo 15 del motor. Los puntos se envían como texto matemático, admitiendo fracciones y constantes. La ecuación implícita se envía como una sola cadena; el motor identifica sus dos variables. No se interpreta ni calcula la matemática en el formulario. Las descripciones del progreso incluyen el orden elegido.

Los errores locales identifican la etiqueta del campo, conservan todos los valores y devuelven el foco al control. Los errores del proceso recuperan el formulario con los datos literales y el foco inicial en la función o ecuación; el protocolo del motor no identifica un campo erróneo, por lo que no se adivina uno. Solo pulsar Calcular vuelve a enviar. Los resultados válidos siguen la presentación, historial y exportación compartidos, según `ResultadoOperacion.es_error`.

Limitaciones matemáticas: se mantienen íntegramente las comprobaciones de dominio, derivabilidad bilateral de Taylor, tangentes unilaterales y verticales y situaciones no certificadas de extremos. La interfaz no amplía el alcance de estos motores.

Verificación manual pendiente con NVDA y JAWS reales, en español e inglés:

- Recorrer las trece opciones; comprobar lectura de ejemplos, etiquetas y orden de Tab/Shift+Tab, foco inicial, Enter para calcular y Escape para cancelar.
- En cada formulario nuevo abrir el catálogo por botón, Shift+F10, Aplicaciones y clic derecho. Recorrer las seis categorías, insertar funciones trigonométricas, inversas, hiperbólicas, logaritmos y exponenciales, además de las cuatro estructuras. Comprobar selección, cursor y foco al aceptar y cancelar.
- Probar órdenes vacíos, decimales y fuera de rango, puntos incorrectos y ecuaciones incompletas. Corregir sin perder datos, cancelar la recuperación y comprobar que no se inicia otro cálculo automáticamente.
- Calcular los cinco ejemplos de la entrega; comprobar lectura desde la primera línea, historial y exportaciones. Probar cancelación durante un cálculo y editor libre. Revisar el diálogo con escalados de 150 % y 200 %.

Registrar lector y versión, Windows, idioma, fecha e incidencias. Las pruebas con controles wx reales y eventos programados no certifican el comportamiento de NVDA o JAWS; estas comprobaciones manuales siguen pendientes.

## Fase 3 y Entrega D: selector por categorías, ecuaciones diferenciales, sistemas y matrices

El selector de operación deja de ser una lista única: el diálogo «Nuevo cálculo guiado» tiene Categoría (foco inicial), Operación, una descripción con la categoría y el ejemplo, Buscar, Continuar (predeterminado) y Cancelar (Escape). Las cinco categorías iniciales son Aritmética y expresiones, Ecuaciones y sistemas, Matrices y álgebra lineal, Cálculo diferencial, y Límites, integrales y EDO; se declaran en `interfaz/formularios_guiados.py` (`CATEGORIAS_OPERACIONES`), de modo que añadir temas de secundaria, bachillerato o universidad es añadir una categoría y sus formularios. Cambiar de categoría selecciona su primera operación sin mover el foco; Buscar filtra en todas las categorías por nombre, ejemplo o categoría, sin distinguir tildes ni mayúsculas, y al vaciarlo vuelve la categoría. Como en el selector anterior, cada opción de la lista dice su nombre y su ejemplo.

Las cinco operaciones restantes tienen formulario propio (`interfaz/dialogos_guiados_avanzados.py`), con el mismo protocolo que los anteriores (datos literales recuperados tras un error del proceso, sin reenvíos automáticos):

- Ecuación diferencial: ecuación, método (Automático, Transformada de Laplace, Serie de potencias, Solución conocida y1), solución y1 (solo visible y en el Tab con su método) y condiciones iniciales opcionales. Se envía al motor una sola cadena con la directiva del método, sin repetirla si ya estaba escrita.
- Sistema por Gauss-Jordan: cantidad de ecuaciones (2 a 6) y los campos Ecuación 1 a N, que se crean en un panel propio para que el Tab siga el orden visual; al cambiar la cantidad se conserva lo escrito. Las casillas vacías se ignoran; hacen falta al menos 2 ecuaciones con signo =.
- Sistema 2x2 por método clásico: método (sustitución, igualación, reducción) y dos ecuaciones.
- Matriz inversa y determinante: dimensión (2x2 a 4x4) y una cuadrícula de campos con nombre y etiqueta «Fila i, columna j». Ctrl+Arriba/Abajo cambian de fila; Ctrl+Izquierda/Derecha cambian de columna solo desde el principio o el final del texto, para no quitar el salto por palabras. Se envía una fila por línea con las columnas separadas por coma, para conservar los espacios internos de cada celda.

«Insertar expresión...» inserta en el último campo matemático que tuvo el foco, y todos los campos matemáticos tienen el menú contextual.

Verificación manual pendiente con NVDA y JAWS reales, en español e inglés:

- Abrir el selector: comprobar el anuncio de Categoría, el recorrido con flechas por las cinco categorías, que la lista se actualiza sin perder el foco y que la descripción es consultable. Probar Buscar con y sin tildes, una búsqueda sin resultados (Continuar deshabilitado) y la vuelta a la categoría al vaciarla.
- En la ecuación diferencial, cambiar el método a y1 y comprobar que el campo aparece en el Tab después de Método sin que el foco salte; volver a Automático y comprobar que desaparece.
- En Gauss-Jordan, cambiar la cantidad de 3 a 6 y a 2 y comprobar los anuncios de los campos nuevos, el orden de Tab y que el texto se conserva.
- En las matrices, recorrer la cuadrícula con Tab y con Ctrl+flechas; comprobar que se anuncia «Fila i, columna j» en cada celda y que Ctrl+Izquierda/Derecha dentro del texto mueve por palabras.
- Provocar un error del motor en cada formulario (`y' = (`, `x+y=1=2`, una matriz singular, una celda `(`), corregir y calcular; repetir cancelando la recuperación.
- Revisar los cinco formularios con escalado de 150 % y 200 %.

Las pruebas automáticas (`tests/test_entrega_d_guiada.py`) usan controles wx reales, recorren el Tab con eventos de navegación y calculan en el proceso separado; no certifican los anuncios de los lectores de pantalla.

## Opciones e idioma (Ctrl+,) y barra de menús simplificada

Las preferencias y el idioma están en un solo diálogo modal, «Opciones e idioma» (`interfaz/dialogo_opciones.py`), que se abre con Ctrl+, o desde Operaciones, antes de Salir. La barra queda en seis menús: Operaciones, Cálculo, Álgebra, Resultado, Historial y Ayuda. La casilla «Mostrar el paso a paso» (Ctrl+Shift+P) pasa a Resultado. El diálogo tiene, en este orden de Tab: Idioma / Language (lista con Español y English, cada uno con su nombre), Mostrar el paso a paso en los resultados (casilla), Buscar actualizaciones al iniciar (casilla), Aceptar (predeterminado) y Cancelar (Escape). Cada control tiene la etiqueta creada justo antes y el mismo nombre accesible. Al aceptar, el idioma cambia sin reiniciar (menús, botones, etiquetas y textos de wxWidgets) y el foco vuelve al control que lo tenía; si era el cuadro informativo, que no entra en el Tab, va a la entrada.

Verificación manual pendiente con NVDA y JAWS reales, en español e inglés:

- Pulsar Ctrl+, desde la entrada y desde Resultados (también con la distribución de teclado española): debe anunciarse el título del diálogo y la lista «Idioma / Language» con el idioma actual. Abrirlo también desde Alt, Operaciones.
- Recorrer con Tab y Mayús+Tab; cambiar el idioma con flechas sin que se aplique antes de Aceptar; marcar y desmarcar las casillas con Espacio. Enter acepta y Escape cancela.
- Aceptar un cambio de idioma: comprobar el aviso de confirmación en el idioma nuevo, la lectura de la barra de menús, los botones y las etiquetas, y que el foco vuelve al control de origen sin anuncios repetidos. El resultado que había en pantalla queda en el idioma anterior.
- Cancelar tras cambiar todo: no debe cambiar nada. Desmarcar el paso a paso con un resultado en pantalla: debe mostrarse el resumen sin recalcular.
- Comprobar que Ctrl+Shift+P sigue alternando el paso a paso y que su casilla del menú Resultado refleja el estado; que todos los atajos anteriores siguen funcionando; y revisar el diálogo con escalado de 150 % y 200 %.

Las pruebas automáticas (`tests/test_dialogo_opciones.py`) usan controles wx reales y la ventana principal real con la configuración en una carpeta temporal; no certifican los anuncios de los lectores de pantalla.

## Navegación por teclado (Ctrl+N, F6, Escape) y ayuda en su ventana (F1)

Ctrl+N abre «Nuevo cálculo guiado» (menú Calcular; antes, Operaciones). F6 alterna el foco entre la entrada y Resultados (desde cualquier otro control lleva a Resultados) y Escape en Resultados vuelve a la entrada; Alt+Abajo, Alt+Arriba, Ctrl+C y las teclas de lectura siguen igual. F1 abre el manual en un diálogo modal (`interfaz/dialogo_ayuda.py`): cuadro de solo lectura «Manual de usuario» (foco inicial, al principio) y botón Cerrar; Escape, Cerrar o la X lo cierran y el foco vuelve al control de origen, sin tocar el cuadro de Resultados.

Verificación manual pendiente con NVDA y JAWS reales, en español e inglés:

- F6 desde la entrada, desde Resultados y desde un botón: debe anunciarse el control de destino con su etiqueta («Resultados», «Entrada Matemática»). Con Resultados vacío, comprobar que el anuncio («en blanco») se entiende y que F6 o Escape devuelven a la entrada.
- Escape en Resultados con NVDA en modo foco y en modo exploración (en modo exploración NVDA puede quedarse la tecla: comprobar si hace falta pasar a modo foco).
- Ctrl+N desde la entrada y desde Resultados: debe abrirse el selector guiado con el foco en Categoría.
- F1: anuncio del título «Ayuda» y del cuadro «Manual de usuario» con su primera línea; lectura con flechas, Ctrl+Inicio/Fin y «leer todo»; Tab a Cerrar y vuelta; Escape desde el cuadro y desde Cerrar; el foco vuelve al control de origen y el resultado anterior se puede seguir leyendo y copiando. Revisar el diálogo con escalado de 150 % y 200 %.

Las pruebas automáticas (`tests/test_navegacion_teclado_ayuda.py`) usan controles wx reales y la ventana principal real; no certifican los anuncios de los lectores de pantalla.

## Flujo único: menús y atajos abren el formulario guiado

Los menús y atajos de las operaciones calculan directamente si no falta ningún dato; si falta alguno, abren el formulario guiado de esa operación (sin el selector) con la entrada principal en el primer campo y el foco en el dato que falta, con su texto seleccionado (`interfaz_guiada.abrir_formulario`, `formularios_guiados.precarga`). Ya no hay cuadros sueltos encadenados para la variable, el orden, el punto, la tendencia o los límites.

Probado con NVDA real por la persona usuaria (diciembre de 2026). Queda pendiente con JAWS, en español e inglés, la misma lista:

- Ctrl+Shift+T con `exp(x)`: debe anunciarse el título «Polinomio de Taylor» y el campo «Orden del polinomio» con «3» seleccionado; Mayús+Tab lee Variable y Función con lo escrito.
- Ctrl+D con `x*y^2`: foco en «Variable» con «x» seleccionado; escribir `y` y Enter calcula.
- Ctrl+L con `sin(x)/x`: foco en «Valor de tendencia»; elegir Izquierda o Derecha en «Dirección».
- Ctrl+G con una sola ecuación: el diálogo de sistemas con la primera ecuación escrita y el foco en «Ecuación 2».
- Escape en cualquiera de ellos: se cierra sin calcular y el foco vuelve a la entrada, con su texto intacto. Tras un error del motor, el formulario vuelve con los datos escritos.
- Simplificar, Factorizar, Resolver y Derivar con una sola variable siguen calculando sin abrir nada; con la entrada vacía se abre el formulario vacío.

Las pruebas automáticas (`tests/test_flujo_unico_guiado.py`) usan diálogos wx reales y la ventana principal real; no certifican los anuncios de los lectores de pantalla.

## Barra de menús en cuatro menús y exportar desde el historial

La barra tiene Calcular, Resultado, Historial y Ayuda. Calcular: Evaluar (Ctrl+Enter), Nuevo cálculo guiado (Ctrl+N), un submenú por categoría del cálculo guiado (Aritmética y expresiones; Ecuaciones y sistemas; Matrices y álgebra lineal; Cálculo diferencial; Límites, integrales y EDO), Opciones e idioma (Ctrl+,) y Salir. Resultado: Mostrar el paso a paso, submenú Copiar como y Exportar a archivo. Historial: Ver historial. Ayuda: Ayuda (F1), Lista de atajos de teclado (en la ventana de ayuda) y Buscar actualizaciones. Las letras de Alt de los submenús se eligen para que no choquen en ningún idioma. La ventana del historial añade «Exportar operación...» (Alt+X) y «Exportar todo el historial...» (Alt+T), en el orden de Tab: lista, Mostrar, Usar entrada, Copiar resultado, Exportar operación, Exportar todo el historial, Eliminar, Borrar todo y Cerrar. Ctrl+Mayús+E sigue exportando el historial desde la ventana principal.

Verificación manual pendiente con NVDA y JAWS reales, en español e inglés:

- Alt: recorrer los cuatro menús; en Calcular, entrar en cada submenú con Flecha derecha y comprobar que se anuncian la operación y su atajo. Probar las letras de Alt de las categorías.
- Ayuda > Lista de atajos de teclado: lectura de la lista con las flechas y cierre con Escape, con el foco de vuelta.
- Historial: recorrer los botones con Tab; Exportar operación y Exportar todo el historial abren el diálogo Guardar como sobre el historial y, al terminar, el foco vuelve a la lista. Borrar todo y Suprimir hasta vaciar: el foco pasa a Cerrar.
- Comprobar que siguen funcionando todos los atajos de las operaciones, Ctrl+Mayús+E y Ctrl+C en el historial.

Las pruebas automáticas (`tests/test_menus_categorias.py`) usan menús y diálogos wx reales; no certifican los anuncios de los lectores de pantalla.
