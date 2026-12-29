/* FitnessDPR: versión en inglés. Traduce los textos fijos de la página al vuelo.
   Los nombres de jugadores, equipos y competiciones no se tocan. */
(() => {
const KEY = 'fdpr-lang';
const q = new URLSearchParams(location.search).get('lang');
if (q === 'en' || q === 'es') try { localStorage.setItem(KEY, q); } catch (e) {}
let lang = 'es';
try { lang = localStorage.getItem(KEY) || ''; } catch (e) {}
if (lang !== 'en') lang = 'es'; // siempre en español salvo que se elija inglés

const D = {
  "Mi colección: matchworn y cromos": "My collection: matchworn and stickers", "Camisetas, botas y guantes usados en partido por los propios jugadores, y bufandas de muchos equipos. También colecciono cromos de fútbol: álbumes Adrenalyn de LaLiga desde 2009/2010. Todo lo matchworn, desde noviembre de 2025.": "Shirts, boots and gloves worn in matches by the players themselves, plus scarves from many clubs. I also collect football stickers: LaLiga Adrenalyn albums since 2009/2010. All the matchworn, since November 2025.", "álbumes de cromos": "sticker albums",
  'Nuevo, con plástico': 'New, still wrapped', 'Segunda mano, como nuevo': 'Second-hand, like new', '2ª mano': 'Used', 'Pedir marco': 'Order frame',
  'Cuadros, merch y cromos': 'Frames, merch & stickers', 'Cuadros personalizados, merch, marcos y cromos. Elige tu producto y pídelo en un minuto.': 'Custom frames, merch, picture frames and stickers. Pick your product and order it in a minute.', 'Marcos para cuadros': 'Picture frames', 'Para camisetas, fotos y pósters': 'For shirts, photos and posters', 'Desde 10 € · envío aparte': 'From €10 · shipping extra', 'Stock limitado': 'Limited stock', 'Cromos de fútbol': 'Football stickers', 'Adrenalyn de muchas temporadas': 'Adrenalyn from many seasons', 'Lotes y sueltos': 'Lots and singles', '¿Cuál quieres?': 'Which one?', 'Pedir marco': 'Order frame', 'Pedir cromos': 'Order stickers',
  'Cromos': 'Stickers', 'Mis cromos': 'My stickers', '¿Tienes alguno?': 'Got any?', 'Escríbeme por Instagram y lo hablamos.': 'Message me on Instagram and we’ll talk.', 'Me falta el álbum': 'I’m missing the album',
  'Hablemos': 'Let’s talk', 'Para marcas y clubes': 'For brands and clubs', 'Escríbeme al correo': 'Email me', ' · se abre tu correo en un clic': ' · opens your email in one click', 'Cuéntame tu proyecto': 'Tell me about your project', 'Reels patrocinados, UGC, anuncios, clubes o eventos: rellena el formulario y te contesto.': 'Sponsored reels, UGC, ads, clubs or events: fill in the form and I’ll reply.', 'Ver todo mi contenido en Instagram →': 'See all my content on Instagram →',
  'Prensa': 'Press', 'Me han entrevistado': 'Interviews',
  'Cuadros personalizados desde 15 € y taza FitnessDPR': 'Custom frames from €15 and the FitnessDPR mug', 'Tienda FitnessDPR': 'FitnessDPR Shop',
  'Desde 15 € · envío aparte': 'From €15 · shipping extra', 'Precios': 'Prices', '10x15 cm: 15 € · 20x25 cm: 20 € · 20x30 cm: 25 € · otra medida: te paso presupuesto': '10x15 cm: €15 · 20x25 cm: €20 · 20x30 cm: €25 · other sizes: I’ll send a quote', '1. Me cuentas qué quieres · 2. Te confirmo el diseño · 3. Lo preparo para ti': '1. Tell me what you want · 2. I confirm the design · 3. I prepare it for you',
  '20 € · envío aparte': '€20 · shipping extra', '20 € por taza': '€20 per mug', 'Envío': 'Shipping', 'Aparte, según dónde se envíe': 'Extra, depending on destination', 'Empieza el reto: 98 equipos en 1 temporada': 'The challenge begins: 98 teams in 1 season',
  'Mis mejores vídeos': 'My best videos', 'Cómo enmarcar una camiseta usada en partido': 'How to frame a match-worn shirt',
  'Grabo con iPhone 17 Pro Max, estabilizador Hohem y micro Hollyland': 'I film with an iPhone 17 Pro Max, a Hohem gimbal and a Hollyland mic', 'Más detalles de mi equipo': 'More about my gear',
  'Soy de Barcelona y creo contenido sobre fútbol, camisetas matchworn y la vida de coleccionista. También me encanta viajar.': 'I’m from Barcelona and I create content about football, match-worn shirts and collector life. I also love travelling.',
  "Tu jugador, tu equipo o tu foto": "Your player, your team or your photo", "Precio según tamaño": "Price depends on size", "Personalizar y pedir": "Customise and order", "Negra con el logo FitnessDPR": "Black with the FitnessDPR logo", "Pedir taza": "Order mug", "Ver producto →": "View product →", "Tu jugador, tu equipo o tu propia foto en un cuadro único y personalizado. Cuéntame cómo lo quieres y te contesto con las opciones y el precio.": "Your player, your team or your own photo in a unique custom frame. Tell me how you want it and I’ll reply with options and the price.", "Tamaños": "Sizes", "10x15 cm · 20x25 cm · 20x30 cm · a medida": "10x15 cm · 20x25 cm · 20x30 cm · custom", "Diseño": "Design", "Con tu jugador, tu equipo o tu propia foto": "With your player, your team or your own photo", "Personalización": "Personalisation", "Nombre, dorsal, colores, texto o fecha": "Name, number, colours, text or date", "Fotos": "Photos", "Puedes mandarme hasta 3 fotos con el pedido": "You can send me up to 3 photos with the order", "Cómo funciona": "How it works", "1. Me cuentas qué quieres · 2. Te contesto con opciones y precio · 3. Lo preparo para ti": "1. Tell me what you want · 2. I reply with options and price · 3. I make it for you", "Precio": "Price", "Según el tamaño: te paso presupuesto sin compromiso": "Depends on size: I’ll send you a no-obligation quote", "Taza negra con el logo de FitnessDPR y @fitnessdpr. Para el café de antes del partido o para regalar a un futbolero.": "Black mug with the FitnessDPR logo and @fitnessdpr. For your pre-match coffee or as a gift for a football fan.", "Color": "Colour", "Logo FitnessDPR a los dos lados, con @fitnessdpr": "FitnessDPR logo on both sides, with @fitnessdpr", "Cantidad": "Quantity", "Desde 1 unidad": "From 1 unit", "Pregúntame el precio y el envío": "Ask me for the price and shipping", "💬 ¿Dudas? ": "💬 Questions? ", "← Volver a la tienda": "← Back to the shop",
  "Más sobre mí": "More about me", "Conóceme": "Get to know me", "Mis redes": "My socials", "Instagram, TikTok y YouTube": "Instagram, TikTok and YouTube", "Entrevistas": "Interviews", "Mi equipo": "My gear", "Lo que uso para grabar y editar": "What I use to film and edit",
  "Cuadros personalizados y merch de FitnessDPR. Elige tu producto y pídelo en un minuto.": "Custom frames and FitnessDPR merch. Pick your product and order it in a minute.", "Tu jugador, tu equipo o tu propia foto en un cuadro único y personalizado.": "Your player, your team or your own photo in a unique, custom frame.",
  "Cuadros y merch": "Frames & merch",
  "Tienda ": "Shop ", "Cuadros personalizados hechos a mano por mí y merch de FitnessDPR. Elige tu producto y pídelo en un minuto.": "Custom frames handmade by me and FitnessDPR merch. Pick your product and order it in a minute.", "✋ Hecho a mano": "✋ Handmade", "🎨 100% personalizado": "🎨 100% custom", "💬 Te atiendo yo": "💬 I reply personally", "📦 Preparado con cariño": "📦 Packed with care", "Productos": "Products", "Elige el tuyo": "Pick yours", "Personalizado": "Custom", "Cuadro personalizado": "Custom frame", "Tu jugador, tu equipo o tu propia foto en un cuadro único, diseñado y hecho a mano.": "Your player, your team or your own photo in a unique, handmade frame.", "A medida": "Custom size", "Precio según tamaño · te paso presupuesto": "Price depends on size · I’ll send you a quote", "Personalizar y pedir →": "Customise and order →", "Taza negra con el logo de FitnessDPR y @fitnessdpr. Para el café de antes del partido o para regalar.": "Black mug with the FitnessDPR logo and @fitnessdpr. For your pre-match coffee or as a gift.", "Negra": "Black", "Logo FitnessDPR": "FitnessDPR logo", "Pregúntame el precio": "Ask me for the price", "Pedir taza →": "Order mug →", "💬 ¿Tienes dudas o prefieres hablarlo? ": "💬 Questions, or prefer to chat? ", "Escríbeme por Instagram →": "Message me on Instagram →", "Trabajos hechos": "Past work", "Pide tu cuadro personalizado": "Order your custom frame", "Pide tu taza FitnessDPR": "Order your FitnessDPR mug", "Merch FitnessDPR": "FitnessDPR merch", "Cuéntame qué cuadro quieres y te contesto yo con las opciones y el precio.": "Tell me what frame you want and I’ll reply with options and the price.", "Dime cuántas quieres y te contesto yo con el precio y el envío.": "Tell me how many you want and I’ll reply with the price and shipping.", "¿Cuántas tazas?": "How many mugs?", "Enviar pedido →": "Send order →",
  "Merch": "Merch", "Tazas FitnessDPR": "FitnessDPR mugs", "Taza FitnessDPR": "FitnessDPR mug", "Nuevo": "New", "Taza negra con el logo de FitnessDPR y @fitnessdpr. Para el café de antes del partido o para regalar a un futbolero.": "Black mug with the FitnessDPR logo and @fitnessdpr. For your pre-match coffee or as a gift for a football fan.", "💬 Pedir por Instagram": "💬 Order on Instagram", "✉️ Pedir por email": "✉️ Order by email",
  "Fútbol, camisetas ": "Football, shirts ", "y cuadros": "and frames", "Soy David, de Barcelona. Hago cuadros de fútbol a mano, creo contenido para marcas y clubes y colecciono camisetas usadas en partido.": "I’m David, from Barcelona. I make handmade football frames, create content for brands and clubs, and collect match-worn shirts.", "🖼️ Cuadros por encargo": "🖼️ Custom frames", "🤝 Colaboraciones": "🤝 Collaborations", "👕 Mi colección": "👕 My collection", "Mi colección matchworn": "My matchworn collection", "Camisetas, botas y guantes usados en partido por los propios jugadores, y bufandas de muchos equipos. Todo desde noviembre de 2025.": "Shirts, boots and gloves worn in matches by the players themselves, plus scarves from many clubs. All since November 2025.", "piezas matchworn": "matchworn pieces", "Ver toda la colección →": "See the full collection →", "Cuadros": "Frames", "← Inicio": "← Home", "Disponible para encargos y colaboraciones": "Available for orders and collaborations", "Creador de contenido de fútbol desde Barcelona. Me encanta viajar y conocer estadios de fútbol, y colecciono camisetas matchworn, bufandas y todo tipo de cromos.": "Football content creator from Barcelona. I love travelling and visiting football stadiums, and I collect match-worn shirts, scarves and all kinds of football stickers.",
  'Con jugadores': 'With players', 'Valoraciones': 'Reviews', 'Algunos de los cuadros que he hecho.': 'Some of the frames I’ve made.', 'Cuadros que he entregado en mano a los propios jugadores.': 'Frames I’ve handed to the players themselves.',
  'Lo que dicen quienes ya tienen su cuadro.': 'What people who already have their frame say.', '💬 Muy pronto, capturas de lo que dicen los jugadores y clientes.': '💬 Coming soon: what players and customers say.',
  'Tienda': 'Shop', 'Cuadros ': 'Frames ', 'hechos por mí': 'made by me', 'Cada cuadro es único y lo preparo a mano. Si quieres uno a tu gusto, hazme tu encargo.': 'Each frame is unique and handmade by me. Want one your way? Place a custom order.',
  'Galería': 'Gallery', 'Mis cuadros': 'My frames', '🖼️ Muy pronto, fotos de mis cuadros.': '🖼️ Photos of my frames coming soon.', 'A medida': 'Custom', 'Haz tu encargo': 'Custom order', 'Haz tu encargo de cuadro': 'Order a custom frame',
  'Cuéntame cómo lo quieres y te lo hago.': 'Tell me how you want it and I’ll make it.', 'Si lo prefieres, cuéntamelo por mensaje.': 'If you prefer, tell me by message.', '← Volver a la tienda': '← Back to the shop', 'Encargo a medida': 'Custom order',
  'Cuéntame qué cuadro quieres y te contesto yo con las opciones.': 'Tell me what frame you want and I’ll reply with the options.', 'Tipo de cuadro': 'Frame type', 'Con camiseta': 'With a shirt', 'Con foto': 'With a photo', 'Otro': 'Other', 'Tamaño': 'Size', 'Pequeño': 'Small', 'Mediano': 'Medium', 'Grande': 'Large',
  'Equipo, jugador o tema': 'Team, player or theme', '¿Cómo lo quieres?': 'How do you want it?', 'Colores, texto, para quién es, fecha…': 'Colours, text, who it’s for, date…', 'Enviar encargo →': 'Send order →',
  'Me llega directamente. Te contesto lo antes posible.': 'It reaches me directly. I’ll reply as soon as I can.', 'Enviando…': 'Sending…', '✓ ¡Mensaje enviado!': '✓ Message sent!', '← Volver': '← Back',
  '← Volver a Colabora': '← Back to Work with me', 'Para marcas y agencias': 'For brands and agencies', 'Rellena esto y te contesto yo con ideas y presupuesto.': 'Fill this in and I’ll reply myself with ideas and a quote.',
  'Cuéntame tu proyecto': 'Tell me about your project', 'Nombre': 'Name', 'Marca o web': 'Brand or website', 'Tipo de contenido': 'Content type', 'Nº de vídeos': 'Number of videos', '¿Qué necesitas?': 'What do you need?', 'Enviar mensaje →': 'Send message →',
  'Se abrirá tu app de correo con el mensaje listo para enviar.': 'Your email app will open with the message ready to send.', 'Aún no lo sé': 'Not sure yet', 'Reel patrocinado': 'Sponsored reel', 'Anuncio o mención': 'Ad or mention', 'Club o evento': 'Club or event', 'Más de 5': 'More than 5',
  'Para marcas, agencias y colaboraciones.': 'For brands, agencies and collaborations.',
  'países visitados': 'countries visited', '✈ Viajes y fútbol': '✈ Travel and football', '15 países ': '15 countries ', 'y contando': 'and counting', 'y más…': 'and more…', 'Ver mis viajes en Instagram ': 'See my travels on Instagram ',
  'Grabo en primera persona hoteles, experiencias, ciudades y estadios, con planos que dan ganas de ir.': 'I film hotels, experiences, cities and stadiums first-hand, with shots that make you want to go.',
  'Soy de Barcelona y creo contenido sobre fútbol, camisetas matchworn y la vida de coleccionista. También me encanta viajar. Si tu marca encaja, hagamos algo juntos.': 'I’m from Barcelona and I create content about football, match-worn shirts and collector life. I also love travelling. If your brand fits, let’s make something together.',
  'Viajes': 'Travel', 'He estado en': 'I’ve been to', 'Maldivas': 'Maldives', 'Cabo Verde': 'Cape Verde', 'Dubái': 'Dubai', 'Prensa': 'Press', 'Entrevista sobre mi colección.': 'Interview about my collection.',
  'Disponible para colaboraciones': 'Available for collaborations', 'Para marcas': 'For brands', 'Mira mi contenido': 'See my content', 'Reels de fútbol, camisetas y estadios en Instagram.': 'Football, shirt and stadium reels on Instagram.',
  'Quiero un vídeo para mi marca': 'I want a video for my brand', 'Reels patrocinados, contenido UGC, anuncios y menciones.': 'Sponsored reels, UGC content, ads and mentions.', '¿Cuánto cuesta?': 'How much does it cost?', 'Presupuesto a medida según lo que necesites.': 'Custom quote based on what you need.',
  'Mis redes': 'My socials', 'Sígueme': 'Follow me', 'Hablemos': "Let's talk", 'Sin intermediarios': 'No middlemen', 'Escríbeme por Instagram': 'Message me on Instagram', 'Te contesto yo, es la vía más rápida.': 'I reply myself, it’s the fastest way.', 'Envíame un email': 'Send me an email',
  '👤 Guardar contacto': '👤 Save contact', '✉️ Copiar email': '✉️ Copy email', '✓ Email copiado': '✓ Email copied', '1.425 seguidores': '1,425 followers',
  // pestañas y cabecera
  'Colección': 'Collection', 'Bufandas': 'Scarves', 'De tienda': 'Retail', 'Mapa': 'Map', 'Reto 26/27': 'Challenge 26/27', 'Mi equipo': 'My gear', 'Marcas': 'Brands', 'Colabora': 'Work with me', 'Para marcas y clubes': 'For brands and clubs', 'Trabajemos': "Let's work", 'juntos': 'together',
  'Creo contenido sobre fútbol, camisetas matchworn y la vida de coleccionista. Si tu marca encaja, hagamos algo juntos.': 'I create content about football, match-worn shirts and collector life. If your brand fits, let’s make something together.',
  'visualizaciones en un solo reel': 'views on a single reel', 'cuentas alcanzadas con ese reel': 'accounts reached with that reel', 'seguidores en Instagram': 'Instagram followers', 'piezas en la colección': 'pieces in the collection',
  'Qué puedo hacer': 'What I can do', 'Reels patrocinados': 'Sponsored reels', 'Tu marca integrada en mis vídeos de fútbol y camisetas.': 'Your brand built into my football and shirt videos.',
  'Contenido UGC': 'UGC content', 'Vídeos y fotos con tu producto para tus redes y anuncios.': 'Videos and photos with your product for your socials and ads.',
  'Anuncios y menciones': 'Ads and mentions', 'Stories, publicaciones y menciones en mi perfil.': 'Stories, posts and mentions on my profile.',
  'Clubes y eventos': 'Clubs and events', 'Cobertura de partidos, presentaciones y colaboraciones.': 'Match coverage, launches and collaborations.', 'Lo que uso para grabar y editar los vídeos': 'What I use to film and edit my videos',
  'Móvil': 'Phone', 'Portátil': 'Laptop', 'Estabilizador': 'Gimbal', 'Micrófono inalámbrico': 'Wireless mic', 'Mi rincón de grabación': 'My recording corner', 'Otra medida': 'Other size', 'Email (para contestarte)': 'Email (so I can reply)', 'Ej.: Pedri, FC Barcelona': 'E.g. Pedri, FC Barcelona', 'Fotos para el cuadro': 'Photos for the frame', 'Opcional · hasta 3 fotos (la tuya, la del jugador, la camiseta…)': 'Optional · up to 3 photos (yours, the player, the shirt…)', '¿Qué medida quieres?': 'What size do you want?', 'Ej.: 30x40 cm': 'E.g. 30x40 cm', 'Espacio para podcast y entrevistas': 'Podcast & interview space', 'Un sitio preparado para grabar podcasts, entrevistas y charlas con invitados': 'A space set up to record podcasts, interviews and chats with guests',
  'Con él grabo todos los vídeos': 'I film all my videos with it', 'Donde edito los vídeos': 'Where I edit my videos',
  'Para que las tomas salgan estables': 'Keeps every shot steady', 'Para que se me oiga bien': 'So you can hear me clearly', 'Ver en tienda': 'See in store',
  'Camisetas usadas': 'Worn shirts', 'Botas y accesorios': 'Boots & accessories',
  '▶ De qué va el reto': '▶ What the challenge is about', 'Entrevistas': 'Interviews', 'Contacto': 'Contact',
  'Escríbeme': 'Message me', 'por Instagram': 'on Instagram', 'Email': 'Email', '🤝 Colabora': '🤝 Work with me',
  'Colección personal de camisetas usadas en partido por los propios jugadores. Botas, guantes, bufandas, etc.\nTodo desde Noviembre de 2025':
    'Personal collection of shirts worn in matches by the players themselves. Boots, gloves, scarves and more.\nAll since November 2025',
  // hojas y filtros
  'Todo': 'All', 'Todas': 'All', 'Todos': 'All', 'pieza': 'piece', 'piezas': 'pieces',
  'Femenino': 'Women', 'Selecciones y otros países': 'National teams & other countries', 'Otros': 'Other', 'Amateur': 'Amateur',
  'Otros (fútbol base y regional)': 'Youth & regional football', 'Otros deportes': 'Other sports', 'Selecciones': 'National teams',
  'Fútbol': 'Football', 'Fútbol sala': 'Futsal', 'Vóley': 'Volleyball', 'Básquet': 'Basketball',
  'Elige una categoría y filtra por temporada, equipo o tipo': 'Pick a category and filter by season, team or type',
  'Camisetas de tienda': 'Retail shirts', 'Bufandas de clubes, selecciones y partidos': 'Club, national team and match scarves',
  'Camisetas de tienda, aparte de las usadas en partido': 'Retail shirts, kept apart from the match-worn ones',
  'Todas las competiciones': 'All competitions', 'Todos los países': 'All countries', 'Países': 'Countries',
  'Provincias de España': 'Provinces of Spain', 'Todas las temporadas': 'All seasons', 'Sin temporada': 'No season',
  'Todos los equipos': 'All teams', 'Quitar': 'Remove', 'Ver todas': 'Show all', 'Toda la colección': 'Whole collection',
  'No hay piezas con estos filtros.': 'No pieces match these filters.', 'Oculta': 'Hidden',
  'Buscar jugador, equipo, partido…': 'Search player, team, match…', 'Buscar': 'Search', 'Temporada': 'Season', 'Equipo': 'Team',
  'Competición': 'Competition', 'País o provincia': 'Country or province', 'Secciones': 'Sections',
  // tipos
  'Camiseta de partido': 'Match shirt', 'Camiseta de entreno': 'Training shirt', 'Pantalón': 'Shorts', 'Botas': 'Boots',
  'Zapatillas': 'Trainers', 'Guantes': 'Gloves', 'Espinilleras': 'Shin pads', 'Tarjeta': 'Card', 'Camiseta de árbitro': 'Referee shirt',
  'Camiseta (edición especial)': 'Shirt (special edition)', 'Bufanda': 'Scarf', 'Camiseta de tienda': 'Retail shirt',
  'Camiseta de tienda (réplica)': 'Retail shirt (replica)', 'Otro': 'Other',
  'camiseta de partido': 'match shirt', 'camisetas de partido': 'match shirts', 'camiseta de entreno': 'training shirt',
  'camisetas de entreno': 'training shirts', 'tarjeta': 'card', 'tarjetas': 'cards', 'pantalón': 'shorts', 'pantalones': 'shorts',
  'botas': 'boots', 'guantes': 'gloves', 'espinilleras': 'shin pads', 'bufanda': 'scarf', 'bufandas': 'scarves',
  'de tienda': 'retail', 'otra': 'other', 'otras': 'other',
  // ficha
  'Cerrar': 'Close', 'Anterior': 'Previous', 'Siguiente': 'Next', 'desliza': 'swipe', 'Jugador': 'Player', 'Tipo': 'Type',
  'Partido': 'Match', 'Fecha': 'Date', 'Resultado': 'Result', 'Detalles': 'Details', 'Compartir': 'Share',
  'Subir a story': 'Share to story', 'Compartir en Instagram': 'Share on Instagram', '🔍 Buscar y filtrar': '🔍 Search and filter', 'Subir a Instagram ▾': 'Share to Instagram ▾', 'Para el feed, 4:5': 'Feed 4:5', 'Subir a post': 'Share as post', 'Compartir enlace': 'Share link', 'Ver toda la colección': 'See the whole collection', 'Más del mismo equipo': 'More from this team',
  'Más de la colección': 'More from the collection', 'Inicio': 'Home', 'Copiar enlace': 'Copy link',
  // mapa y reto
  'Mapa de la colección': 'Collection map', 'Toca un país o una provincia para ver sus piezas': 'Tap a country or province to see its pieces',
  'El mundo': 'The world',
  'Una camiseta usada de cada equipo de LaLiga, LaLiga 2, 1ª, 2ª y 3ª RFEF': 'One worn shirt from every team in LaLiga, LaLiga 2 and the 1st, 2nd and 3rd RFEF',
  '▶ Mira de qué va el reto en Instagram': '▶ Watch what the challenge is about on Instagram', 'equipos conseguidos': 'teams collected',
  // colabora
  'Colabora conmigo': 'Work with me',
  '¿Tienes una idea? Escríbeme y la hacemos juntos.': 'Got an idea? Message me and let’s make it happen.',
  'Si eres un club, una marca, un jugador, un medio o un coleccionista y te apetece hacer algo conmigo, escríbeme. Me encanta colaborar con gente que vive el fútbol y las camisetas tanto como yo.':
    'If you are a club, a brand, a player, the media or a collector and fancy doing something with me, get in touch. I love working with people who live football and shirts as much as I do.',
  'Camisetas y cuadros': 'Shirts and frames', 'Contenido para redes': 'Social media content', 'Marcas y clubes': 'Brands and clubs',
  '💬 Escríbeme por Instagram': '💬 Message me on Instagram', '✉ Enviar un email': '✉ Send an email',
  'Contenido sobre tu club': 'Content about your club', 'Camisetas para el reto': 'Shirts for the challenge',
  'Entrevistas': 'Interviews',
  'Camisetas y bufandas. Toca un país o una provincia para verlas': 'Shirts and scarves. Tap a country or province to see them',
};
const COUNTRY = {'España':'Spain','Bélgica':'Belgium','Egipto':'Egypt','Perú':'Peru','Estados Unidos':'United States','Reino Unido':'United Kingdom',
  'Francia':'France','Italia':'Italy','Alemania':'Germany','Países Bajos':'Netherlands','Brasil':'Brazil','México':'Mexico','Marruecos':'Morocco',
  'Suiza':'Switzerland','Cabo Verde':'Cape Verde','Colombia':'Colombia','Austria':'Austria','Turquía':'Turkey','Grecia':'Greece','Arabia Saudí':'Saudi Arabia','Emiratos Árabes':'UAE','Catar':'Qatar','Japón':'Japan',
  'Canadá':'Canada','Irlanda':'Ireland','Dinamarca':'Denmark','Suecia':'Sweden','Noruega':'Norway','Polonia':'Poland','Chequia':'Czechia',
  'Croacia':'Croatia','Serbia':'Serbia','Rumanía':'Romania','Ucrania':'Ukraine','Rusia':'Russia','Sudáfrica':'South Africa','Costa de Marfil':'Ivory Coast',
  'Argelia':'Algeria','Túnez':'Tunisia','Corea del Sur':'South Korea'};
Object.assign(D, COUNTRY);
const MES = {ene:'Jan',feb:'Feb',mar:'Mar',abr:'Apr',may:'May',jun:'Jun',jul:'Jul',ago:'Aug',sep:'Sep',oct:'Oct',nov:'Nov',dic:'Dec'};
const pl = (n, s, p) => n + ' ' + (+n === 1 ? s : p);
const RULES = [
  [/^Ver también (\d+) (bufandas?|piezas?) de (.+)$/, (m, n, w, g) => 'See ' + (w[0] === 'b' ? pl(n, 'scarf', 'scarves') : pl(n, 'piece', 'pieces')) + ' from ' + (COUNTRY[g] || g)],
  [/^(\d+) piezas?$/, (m, n) => pl(n, 'piece', 'pieces')],
  [/^(\d+) bufandas?$/, (m, n) => pl(n, 'scarf', 'scarves')],
  [/^(\d+) fotos?$/, (m, n) => pl(n, 'photo', 'photos')],
  [/^(\d+) (países|país)$/, (m, n) => pl(n, 'country', 'countries')],
  [/^(\d+) (provincias|provincia)$/, (m, n) => pl(n, 'province', 'provinces')],
  [/^Faltan (\d+)$/, (m, n) => n + ' to go'],
  [/^Ver más \((\d+)\)$/, (m, n) => `Show more (${n})`],
  [/^(\d{1,2}) (ene|feb|mar|abr|may|jun|jul|ago|sep|oct|nov|dic) (\d{4})$/, (m, d, mo, y) => `${d} ${MES[mo]} ${y}`],
  [/^(.+) \((\d+)\)$/, (m, a, n) => D[a] ? `${D[a]} (${n})` : m],
  [/^(.+): (\d+)$/, (m, a, n) => D[a] ? `${D[a]}: ${n}` : m],
];
const CAT = Object.entries(D).filter(([k]) => /^[a-zó ]+$/.test(k) && k === k.toLowerCase()).sort((a, b) => b[0].length - a[0].length);
function tr(s, el) {
  const t = s.trim(); if (!t) return s;
  const pre = s.slice(0, s.indexOf(t)), post = s.slice(s.indexOf(t) + t.length);
  let r = D[t];
  if (r === undefined) for (const [re, f] of RULES) { if (re.test(t)) { r = t.replace(re, f); if (r === t) r = undefined; break; } }
  if (r === undefined && el && el.closest && el.closest('.lead')) {
    // "Toda la colección: 3 camisetas de partido, 2 botas y 1 bufanda"
    const i = t.lastIndexOf(': ');
    if (i > 0) {
      let who = t.slice(0, i).split(' · ').map(x => D[x] || x).join(' · '), rest = t.slice(i + 2);
      if (rest === 'nada todavía') rest = 'nothing yet';
      else { CAT.forEach(([k, v]) => { rest = rest.replace(new RegExp('(\\d+) ' + k + '(?=,| y |$)', 'g'), '$1 ' + v); }); rest = rest.replace(/ y (?=\d)/, ' and '); }
      r = who + ': ' + rest;
    }
  }
  if (r === undefined && t.includes(' · ')) { const parts = t.split(' · ').map(x => tr(x)); const j = parts.join(' · '); if (j !== t) r = j; }
  return r === undefined ? s : pre + r + post;
}
const ATTRS = ['placeholder', 'aria-label', 'label', 'title'];
function walk(root) {
  if (root.nodeType === 3) { const n = tr(root.data, root.parentElement); if (n !== root.data) root.data = n; return; }
  if (root.nodeType !== 1 || root.tagName === 'SCRIPT' || root.tagName === 'STYLE' || root.tagName === 'INPUT' && root.type !== 'search') return;
  if (root.dataset && root.dataset.en !== undefined) { if (root.textContent !== root.dataset.en) root.textContent = root.dataset.en; return; }
  ATTRS.forEach(a => { const v = root.getAttribute && root.getAttribute(a); if (v) { const n = tr(v, root); if (n !== v) root.setAttribute(a, n); } });
  for (const c of [...root.childNodes]) walk(c);
}

function toggle() {
  const b = document.createElement('button');
  b.id = 'fdpr-lang'; b.type = 'button';
  b.textContent = lang === 'en' ? 'ES' : 'EN';
  b.setAttribute('aria-label', lang === 'en' ? 'Ver en español' : 'View in English');
  b.onclick = () => { try { localStorage.setItem(KEY, lang === 'en' ? 'es' : 'en'); } catch (e) {} const u = new URL(location.href); u.searchParams.delete('lang'); history.replaceState(history.state, '', u.href); location.reload(); };
  const slot = document.getElementById('lang-slot');
  (slot || document.body).appendChild(b);
  if (slot) b.className = 'in-slot';
}

function start() {
  toggle();
  if (lang !== 'en') return;
  document.documentElement.lang = 'en';
  if (document.documentElement.dataset.titleEn) document.title = document.documentElement.dataset.titleEn;
  walk(document.body);
  new MutationObserver(ms => { for (const m of ms) {
    if (m.type === 'characterData') walk(m.target);
    else if (m.type === 'attributes') walk(m.target);
    else m.addedNodes.forEach(walk);
  } }).observe(document.body, {subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ATTRS});
}
if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
window.FDPR_LANG = lang;
})();
