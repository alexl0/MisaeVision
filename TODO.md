Ha pasado como una semana o por ahí. Se ha estado ejecutando 24 horas todos los días en mi pc. Y veo que por ejemplo en alimerka veo que el historial de precios tiene precios actuales, por lo que veo que los scrapers se estuvieron ejecutando. Aunque no he revisado todos los supermercados.
Lo de que mejorarías:
1. cierto, quizá deberíamos hacer las tarjetas más grandes, o en varias líneas o lo que sea. quizá cuando esto sea para el usuario final se pueda simplificar un poco, pero al menos para pruebas, a mi me viene genial ver toda la info.
2. debe ser por que tenemos la vpn, y a veces no lo pilla bien. pero sin vpn si que salen, así que no hay ningún fallo. las thumbnails funcionan perfectísimamente.
3. el botón de + no lo veo mal. lo estoy probando en un google pixel moderno.
4. si es verdad, me pasa que si hago f5 se me va la cesta.
5. de momento la página de inicio yo la dejaría. creo que está bien como está. si eso más adelante en la aplicación podríamos mejorarla, pero de momento hay muchísimas cosas, bugs y problemas más importantes.
6. si, eso es cierto. debería haber feedback visual. quizá una palomita en lugar del + o algo así. y luego ya dentro del carrito el usuario seleccionará si quiere más unidades o lo que sea.
7. el lio de los precios es una cuestión bastante gorda que tratar. más adelante en este mensaje verás que hay más cosas relacionadas y tenemos que repensarlo todo y ver cómo hacemos.

A parte de estas cosas, estos días he estado probando la app, y he encontrado muchas cosas que se pueden mejorar. no obstante, hay tantas cosas de momento, que sería un completo caos intentar tratarlo todo a la vez. tenemos que hacer como una lista, quizá un tasks.md o TODO.md o algo así, para ir metiendo punto por punto, y luego ir poco a poco solucionando cada cosa una por una, y probando bien antes de pasar a la siguiente.
Te mando todas las cosas que estuve pensando, y de momento mi objetivo no es desarrollar, sino hacer ese TODO y organizar todo lo que hemos probado y las conclusiones a las que hemos llegado, así como las tareas y siguientes pasos para mejorar.

# Cosas para mejorar

1. [ESTE PUNTO ES PARA LA IA DE PAGO QUE TIENE ACCESO AL PROYECTO PRIVADO DE LOS SCRAPERS] Han pasado varios días, y me gustaría revisar los logs de todos los scrapers para ver si hubo algún error, si se ejecutaron correctamente y tal. No se puede mirar? Aunque bueno eso quizá es más bien tarea de la otra ia que maneja el proyecto privado, pero podemos ponerlo en el TODO también. Revisar todo y ver que hay logs, que los logs están bien, y si hubo algún error y tal.
Con respecto a eso, también comentar que por ejemplo el producto "GALLETAS 755 G." del supermercado "Alimerka" solo tiene: alimerka 3.99€ 5.28€/kg Web 6/16/2026. No tienem más registros en el historial.
Sin embargo, por ejemplo "LECHE ENTERA 1 LITRO", que casualmente está en la categoría "Ofertas", tiene muchísimos registros:
alimerka 0.96€ 0.79€ 0.79€/l Calc Oferta 7/6/2026
alimerka 0.96€ 0.79€ 0.79€/l Calc Oferta 7/5/2026
alimerka 0.96€ 0.79€ 0.79€/l Calc Oferta 7/4/2026
alimerka 0.96€ 0.79€ 0.79€/l Calc Oferta 7/3/2026
alimerka 0.96€ 0.79€ 0.79€/l Calc Oferta 7/2/2026
Y más. De seguido hasta el 
alimerka 0.96€ 0.79€ 0.79€/l Calc Oferta 6/24/2026
Luego faltan algunos días, que tuve el pc apagado, pero vaya, que estos últimos días que lo tuve encendido scrapeó todo. quizá está puesto para que solo scrapee la categoría de ofertas, no lo se.

Alcampo veo que tiene también los registros de los últimos días, bonpreu no, eroski no, familia no, gadisline no, lidl no, aunque bueno lidl es algo especial, no tiene mucho sentido lo del historial ya que son productos rotantes, masymas no, y por último mercadona si.


2. El historial de precios no se si se podrá optimizar. En lugar de almacenar un precio por día, igual se puede optimizar de manera que solo se almacene el precio si cambia, y sino, tomar el último registro.
De esa manera no se almacenan por ejemplo 100 registros del precio de un producto que no ha cambiado en 100 días. Se almacena su precio 1 vez y listo. Por ejemplo, 1€. Y luego si cambia, ya se almacena otro registro, y se entiende que ha estado valiando 1€ hasta ese día. Imagínate que ahora vale 1,50€. Pues se entiende que si ese precio de 1,50€ se pone hoy, y el último registro que había era el 1€ de hace cien días, pues estuvo esos cien días valiendo 1€. Así tenemos un historial sin almacenar cientos de registros de manera innecesaria. Habría que mirar cómo implementar esta idea.

3. en el campo de buscar por nombre, si escribo por ejemplo "leche " con un espacio, el espacio se borra inmediatamente no se por que. de manera que si quiero buscar "leche entera" tengo que escribir la primera "e" que hay después del espacio, por que si tardo por ejemplo medio segundo ya se borró el espacio, y acabo buscando "lecheentera". eso no debería ser así. hay que mirar cual es el bug.

4. las categorías ahora mismo (esas que se muestran cuando seleccionas uno y solo un supermercado) no filtran al clickar en una. por ejemplo, selecciono alimerka de supermercado, y clicko en alimentación por ejemplo, y no filtra. clicko en subcategorías hasta llegar a la subcategoría más pequeña y tampoco filtra. no se por que. igual tiene algo que ver con lo que se hizo de unificar el código con lo de estadísticas, ni idea. habría que revisar el código y buscar el bug.

5. Coca-cola y coca cola deberían retornar lo mismo. No deberían salir productos diferentes. la búsqueda por nombre no debe ser tan estricta.

6. [ESTO ES TAREA PARA MI, NO PARA LOS AGENTES DE IA DE OPENCODE] la imagen de misaevision, la grande que hay en la página de inicio, tengo que reducir la resolución, y luego subirla a algún sitio (pensar dónde) para que no la cargue de mi servidor (pc dell enchufado 24/7) cada vez que alguien se conecta. de esa maner optimizamos los recursos.

7. habría que valorar si es buena idea establecer un sistema de tags, donde una llm recorra todos los productos, y vaya poniendo tags a los diferentes productos, para luego meterlos en una tabla o lo que sea. igual eso luego ayuda a relacionar mejor los productos. No se si tiene sentido esto o si tiene consonancia con lo que estamos haciendo ahora mismo con los llm matchers. habría que valorar y repensar si lo que estamos haciendo tiene sentido, si falta una tercera fase en el matcher, no lo se. hay que valorarlo.
Por ejemplo, hay estos productos:

POLLO 100% BURGER MEAT 280 G. ALIMERKA AL alimerka Alimerka web Pollo
1.95€ 6.96€/kg
Burger de pollo ME mercadona Mercadona API Burger
3.80€ 7.038€/kg
Burger de pollo gruesa ME mercadona Mercadona API Burger
3.20€ 8.889€/kg
POLLO 100% BURGER MEAT 140 G. AL alimerka Alimerka web Pollo
1.25€ 8.93€/kg 

quizá estaría guay tener las etiquetas, aunque solo sea para que el usuario cuando busque "Hamburguesa de pollo" le aparezca el producto "POLLO 100% BURGER MEAT 280 G." aunque ese producto no tenga explícitamente la palabra "hamburguesa" en el nombre. no lo se. habría que barajar. igual también para recomendaciones se puede poner. igual si un producto tiene ya muchas recomendaciones, pues vale. pero igual hay alguno que no tiene ninguna. igual en ese caso estaría bien tirar de parecidos en sus tags, no lo se. habría que mirar también para que sea computacionalmente viable y tal.





## cosas del scraper:
    Leche entera DELEITE A2 pack 6 x 200 ml
        https://www.gadisline.com/leche-entera-deleite-a2-pack-6-x-200-ml
        1,49 € / el litro, pero en nuestra app pone 8.95€/l Calc 6/16/2026
        no se por qué será. debe ser por que pone 6 x 200 ml. y solo pilló lo de 200 ml. entonces claro, detecta que son solo 200ml por eso es tan caro el litro. que es que gadisline no podía scrapear bien los precios o que?


## cosas del matcher:
    no se por que campurrianas aparece como un grupo. vale, puede que esté bien, pero entonces, no deberían aparecer todas? hay dos grupos, campurrianas y mini campurrianas. y en ambos aparecen solo las mini, y bueno las de chocolate, que es otro producto. no se, yo creo que deberían ir en galletas y punto. por que crear un grupo con cada marca... vale, igual estaría bien si aparecieran las campurrianas de todos los supermercados, pero es que en este caso solo aparecen las minicampurrianas. si que aparecen de alimerka y masymas, pero claro, es que faltan las campurrianas no mini. hay un grupo campurrianas y otro campurrianas mini. vale, me parece bien. son productos diferentes, todo ok. pero claro, en campurrianas, solo hay campurrianas mini.
    ah no VALE PERDÓN ME CONFUNDÍ: solo hay 1 producto en la categoría/grupo campurrianas, y son las 0% azúcar de masymas. luego, en mini campurrianas, hay 3, 2 de alimerka unas normales mini y otras las de con chocolate, y otras las de masymas normales mini. bien.
    ahora, si filtro por marca, y pongo campurrianas, y veo las de alimerka, las campurrianas de verdad normales, que deberían estar en campurrianas, y están en galletas, pero bueno.
    quizá no debería de haber grupo campurrianas, por que para eso ya tenemos la marca. quizá deba estar todo en lo "QUE REALMENTE ES", es decir, qué son las campurrianas? galletas. pues eso, galletas, as simple as that.
    Tu entras en galletas y luego ya buscaras por marca o por nombre o por lo que te de la gana. Pero los grupos deberían estar para eso.

aceite de girasol alto oleico que demonios es? merece categoría / group propio
hay:
    - harina de trigo
    - harina
harina no habría que meterlo dentro de otro? estará en ello la fase 2? veremos cuando termine si lo hace.

Y luego hay categorías que habría que unificar, como por ejemplo "Lima uñas" y "Limas uñas". O hamburguesa vegetal y hamburguesa vegana.
    Quizá para eso nos sirva lo de encontrar parecidos eso de postgres que decías, que había una función o algo. La podemos probar a ver qué tal va.
    O bueno, no se si para eso una fase 3 del matcher estaría bien, no lo se.


### [NO PRIORITARIO] Posible optimización del matcher
Otra cosa, sobre optimizar el matcher, el modelo en la respuesta no está devolviendo más que el json no? no devuelve nada más ni explicaciones ni nada no? entonces eso ya estaría bastante bien.
vaya, que sabe que no está hablando con un humano. Y otra cosa, se podría evitar que devuelva también los ids? son muy largos. quizá con que lo devuelva en el mismo orden en el que se lo mandamos ya vale, no lo se. habría que mirar a ver, cómo hacemos para que no se mezclen ya que son varias iteraciones. quizá si es el batch 1, pues para saber que es ese y no el 2 o el 3, que te devuelvva batch1 y luego todos los group names esos ordenados de la misma manera que se los mandamos, es decir, que correspondan por orden.
y qué info se le está pasando ahora mismo?
Por ejemplo, ahora en la fase 1 sería algo tipo:
{
  "results": {
    "b47bb48f-0b10-4090-b123-4cfbab7a5e21": "Complemento colágeno magnesio",
    "822faf84-3d78-4aff-8bea-e2f94732a6d4": "Irrigador oral",
    "01b5054c-e02b-42a8-b991-8843322497eb": "Bolsas envasado vacío",
    "1a0162c7-e91c-4e74-a2b4-9ca0101dd09e": "Producto desconocido",
    "73f80c5c-35f2-4cb2-9601-1d6f2d55405e": "Bombilla H1",
    etc, etc.
Quizá si sabemos el orden de entrada, y le decimos que lo ponga en ese orden, podemos omitir los ids. aunque no lo se, igual los ids ayudan a asegurarse de que realmente se matchea bien, y son necesarios.
igual no hay que hacer ninguna optimización y ya está bien así. después de todo, el coste del matcher me parece muy barato así que creo que lo mejor es no meternos en esto de momento, y dejarlo para mucho más adelante, cuando ya hayamos solucionado el resto de problemas maś importantes.