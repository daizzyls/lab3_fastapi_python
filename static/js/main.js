
(() => {
  const $ = s => document.querySelector(s);
  const role = document.body.dataset.role || 'anon';

  /* ---------- логирование действий на сервер ---------- */
  const log = action => {
    try {
      fetch('/api/log', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ action })
      }).catch(() => {});
    } catch (e) { /* оффлайн молча терпит */ }
  };
  document.querySelectorAll('form[data-log-on-submit]').forEach(f =>
    f.addEventListener('submit', () => log(f.dataset.logOnSubmit)));

  /* ---------- toast ---------- */
  let toastT;
  function toast(msg) {
    const t = $('#toast'); if (!t) return;
    t.textContent = msg; t.classList.add('show');
    clearTimeout(toastT); toastT = setTimeout(() => t.classList.remove('show'), 2800);
  }

  /* ---------- сессия 5 минут: таймер + ping ---------- */
  const timer = $('#sessTimer');
  if (timer) {
    let s = 300;
    const fmt = () => timer.textContent = Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0');
    fmt();
    setInterval(() => {
      s--; fmt();
      if (s <= 0 && role !== 'anon') location.href = '/login?expired=1';
    }, 1000);
    setInterval(async () => {
      try {
        const r = await fetch('/api/ping', { cache: 'no-store' });
        if (r.status === 401) { location.href = '/login?expired=1'; return; }
        if (r.ok) { const d = await r.json().catch(() => ({})); s = d.left ?? 300; fmt(); }
      } catch (e) {}
    }, 45000);
  }

  /* ---------- вкладки входа/регистрации ---------- */
  document.querySelectorAll('.tab').forEach(tab => tab.addEventListener('click', () => {
    document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
    tab.classList.add('active');
    $('#tab-in')?.classList.toggle('hidden', tab.dataset.tab !== 'in');
    $('#tab-up')?.classList.toggle('hidden', tab.dataset.tab !== 'up');
    log('auth:tab:' + tab.dataset.tab);
  }));

  /* ---------- редактор: добавление блока ---------- */
  const addBtn = $('#addBlock'), nb = $('#newblocks');
  if (addBtn && nb) addBtn.addEventListener('click', () => {
    nb.insertAdjacentHTML('beforeend',
      `<fieldset class="edit-block"><legend>Новый блок</legend>
        <label>Заголовок <input name="title" placeholder="заголовок"></label>
        <label>Текст <textarea name="text" rows="3" placeholder="текст куплета"></textarea></label>
      </fieldset>`);
    log('edit:add-block');
  });

  /* ---------- reveal при скролле ---------- */
  const io = 'IntersectionObserver' in window
    ? new IntersectionObserver(es => es.forEach(x => {
        if (x.isIntersecting) { x.target.classList.add('in'); io.unobserve(x.target); }
      }), { threshold: .12 })
    : null;
  document.querySelectorAll('.reveal').forEach(el => io ? io.observe(el) : el.classList.add('in'));

  /* ============================================================
     КАРТА ДРЕВНЕГО МИРА
     ============================================================ */
  if (!window.L || !$('#map')) return;

  const GEO_BASE = 'https://raw.githubusercontent.com/aourednik/historical-basemaps/master/geojson/';
  
  const ERAS = {
    bc500: { year: '500 до н.э.', label: 'Кир и полисы',   file: 'world_bc500.geojson',
             note: 'Персия держит полмира, Эллада защищается, Рим ещё крошечный' },
    bc323: { year: '323 до н.э.', label: 'наследие Александра', file: 'world_bc323.geojson',
             note: 'Александр только что умер — диадохи делят мир' },
    bc200: { year: '200 до н.э.', label: 'великие войны',  file: 'world_bc200.geojson',
             note: 'Рим против Карфагена, Маурьи против диадохов, Хань набирает силу' },
    bc1:   { year: '1 до н.э.',   label: 'эпоха Августа',  file: 'world_bc1.geojson',
             note: 'Август правит Римом, Хань правит востоком' },
    ad200: { year: '200 н.э.',    label: 'империи в зените', file: 'world_200.geojson',
             note: 'Pax Romana и Шёлковый путь на пике' }
  };
  const ERA_ORDER = ['bc500', 'bc323', 'bc200', 'bc1', 'ad200'];

  /* Державы: имена оригинальные, владения — по эпохам.
     flag = штандарт (у древних государств не было нац. флагов),
     coat = гербовый щит, known = их «известный мир». */
     const EMPIRES = [
       { id:'PER', tape:'ЦАРЬ ЦАРЕЙ', candidates:['achemen','achémén','pers'],
         eras:{ bc500:{ name:'Держава Ахеменидов', pop:'≈ 35 млн душ', area:'≈ 5,5 млн км²' } },
         flag:{ bg:'#3b2a6b', sym:'🦅' }, coat:{ t:'🦅', bg:'#2c2054' },
         known:['HEL','MAC','CAR','QIN','CHU'],
         info:'Держава, которую основал Кир и упорядочил Дарий: сатрапии, Царская дорога от Сард до Сузы и первая в мире почта, что летала быстрее любых слухов. Под знамёнами Ксеркса ходили воины тридцати народов — таких размеров мир ещё не видел. Персы умели не только завоёвывать, но и управлять так, что дань платили без лишнего шума.' },
     
       { id:'EGY', tape:'ΑΙΓΥΠΤΟΣ', candidates:['ptolem','ptolém','egypt','égypte'],
         eras:{
           bc323:{ name:'Держава Птолемеев', pop:'≈ 7 млн земледельцев', area:'≈ 1 млн км²' },
           bc200:{ name:'Держава Птолемеев', pop:'≈ 8 млн египтян и греков', area:'≈ 1 млн км²' }
         },
         flag:{ bg:'#14456e', sym:'👁️' }, coat:{ t:'👁️', bg:'#0f3454' },
         known:['ROM','MAC','SEL','CAR'],
         info:'Царство, где Нил диктует расписание, а цари пишут указы сразу на двух языках. Птолемеи собрали в Александрии всё, что стоило прочесть, — их библиотека была главным стримингом древности. Зерно отсюда кормило пол-Средиземноморья, а золото здесь мерили не весом, а громкостью звона.' },
     
       { id:'ROM', tape:'SENATVS POPVLVSQVE ROMANVS', candidates:['roman','romaine','rome'],
         eras:{
           bc500:{ name:'Римская республика', pop:'≈ 3 млн граждан и союзников', area:'≈ 150 тыс. км²' },
           bc323:{ name:'Римская республика', pop:'≈ 4 млн граждан и союзников', area:'≈ 130 тыс. км²' },
           bc200:{ name:'Римская республика', pop:'≈ 15 млн человек', area:'≈ 1 млн км²' },
           bc1:  { name:'Римская империя',    pop:'≈ 46 млн душ', area:'≈ 2,8 млн км²' },
           ad200:{ name:'Римская империя',    pop:'≈ 55 млн душ', area:'≈ 4 млн км²' }
         },
         flag:{ bg:'#8c1d18', sym:'SPQR', text:true }, coat:{ t:'🐺', bg:'#6e1511' },
         known:['CAR','EGY','MAC','SEL','PAR','HEL','HAN'],
         info:'Город на семи холмах, который начал с деревни на Тибре и закончил хозяином всего Средиземноморья. Римские дороги клали прямее любого флоу, акведуки работали надёжнее расписания релизов, а легионы делали дело так, что провинции просили повторить на бис. Сенат и народ Рима — дуэт, который древний мир слушал тысячу лет.' },
     
       { id:'CAR', tape:'QRT-ḤDŠT', candidates:['carthag'],
         eras:{
           bc500:{ name:'Карфаген', pop:'≈ 2 млн торговцев и союзников', area:'≈ 100 тыс. км² колоний' },
           bc323:{ name:'Карфаген', pop:'≈ 3 млн человек', area:'≈ 130 тыс. км² колоний' },
           bc200:{ name:'Карфаген', pop:'≈ 3 млн человек', area:'≈ 130 тыс. км² колоний' }
         },
         flag:{ bg:'#5b2440', sym:'🌙' }, coat:{ t:'🐎', bg:'#471b32' },
         known:['ROM','HEL','EGY'],
         info:'Город-купец, выросший из финикийской колонии в хозяйку западного моря. Карфагеняне считали прибыль точнее любого битмейкера, их флот держал волну, как бас держит трек, а слоны Ганнибала до сих пор снятся историкам. Рим твердил «Карфаген должен быть разрушен» как припев — потому что боялся его больше всех.' },
     
       { id:'MAC', tape:'ΒΑΣΙΛΕΥΣ', candidates:['macedon','macédoine','alexander','alexandre'],
         eras:{
           bc500:{ name:'Македонское царство', pop:'≈ 1 млн горцев', area:'≈ 60 тыс. км²' },
           bc323:{ name:'Держава Александра Македонского', pop:'≈ 20 млн подданных', area:'≈ 5,2 млн км²' }
         },
         flag:{ bg:'#7a1d18', sym:'☀️' }, coat:{ t:'☀️', bg:'#5e1410' },
         known:['HEL','EGY','MAU','CAR','ROM','PER'],
         info:'Небольшое царство на севере Эллады, из которого выросла держава, чей гром слышно до сих пор. Македонская фаланга стояла плотнее толпы у сцены, сариссы были длиннее очереди за новым релизом, а цари здесь знали: мир слишком мал для одного трона.' },
     
       { id:'SEL', tape:'ΣΕΛΕΥΚΙΔΑΙ', candidates:['seleuc','séleuc'],
         eras:{
           bc323:{ name:'Держава Селевкидов', pop:'≈ 15 млн душ', area:'≈ 2,5 млн км²' },
           bc200:{ name:'Держава Селевкидов', pop:'≈ 25 млн душ', area:'≈ 3,5 млн км²' }
         },
         flag:{ bg:'#20304a', sym:'⚓' }, coat:{ t:'⚓', bg:'#182438' },
         known:['MAU','PAR','EGY','BAC','MAC'],
         info:'Крупнейшее из царств, что распилили между собой полководцы Александра: от Эгейского моря до границ Индии. Селевкиды основывали города десятками, говорили по-гречески и воевали со всеми соседями сразу. Мир с Маурьями, в который вошли даже слоны, доказал: дипломатия древних работала не хуже больших фитов.' },
     
       { id:'MAU', tape:'मौर्य', candidates:['maurya','mauryan','nanda'],
         eras:{
           bc323:{ name:'Нанда и Маурьи', pop:'≈ 20 млн жителей Ганга', area:'≈ 1,5 млн км²' },
           bc200:{ name:'Империя Маурьев', pop:'≈ 50 млн душ', area:'≈ 5 млн км²' }
         },
         flag:{ bg:'#0f6b4f', sym:'☸️' }, coat:{ t:'☸️', bg:'#0b5540' },
         known:['SEL','HEL','BAC'],
         info:'Империя, где Чандрагупта сверг старую династию так, что даже полководцы Александра задумались, а его внук Ашока отказался от войны и заставил уважать себя без единой битвы. Дороги, больницы, указы, высеченные в камне, — Маурьи вели страну, как продюсер ведёт альбом: ни одного проходного трека.' },
     
       { id:'BAC', tape:'ΒΑΚΤΡΙΑ', candidates:['bactri'],
         eras:{ bc200:{ name:'Греко-Бактрийское царство', pop:'≈ 2 млн душ', area:'≈ 1 млн км²' } },
         flag:{ bg:'#3f4f7a', sym:'⚜️' }, coat:{ t:'🐘', bg:'#313e61' },
         known:['MAU','SEL','PAR'],
         info:'Самая дальняя Греция на свете: Зевс здесь уживался с Буддой, монеты чеканили с портретами резче обложек альбомов, а конница уходила походами до самой Индии. Бактрия стояла на перекрестье степей и гор и снимала сливки с каждого каравана молодого Шёлкового пути.' },
     
       { id:'PAR', tape:'ARSAKIDAI', candidates:['parth'],
         eras:{
           bc200:{ name:'Парфянское царство', pop:'≈ 4 млн всадников и земледельцев', area:'≈ 1 млн км²' },
           bc1:  { name:'Парфянская держава Аршакидов', pop:'≈ 10 млн душ', area:'≈ 2,8 млн км²' },
           ad200:{ name:'Парфянская держава Аршакидов', pop:'≈ 10 млн душ', area:'≈ 2,8 млн км²' }
         },
         flag:{ bg:'#5b3a17', sym:'🏹' }, coat:{ t:'🏹', bg:'#472d10' },
         known:['ROM','SEL','KUS','HAN','BAC'],
         info:'Держава, чьи всадники стреляли назад не хуже, чем вперёд, — знаменитый «парфянский выстрел» стал кошмаром римских легионов. Парфяне сидели на перекрёстке всех торговых путей и получали процент с каждого каравана. Даже Рим, который никого не боялся, предпочитал говорить с ними на равных.' },
     
       { id:'KUS', tape:'KUSHANA', candidates:['kushan','koushan'],
         eras:{ ad200:{ name:'Кушанская империя', pop:'≈ 12 млн душ', area:'≈ 2 млн км²' } },
         flag:{ bg:'#6b3050', sym:'🐎' }, coat:{ t:'🐎', bg:'#54243e' },
         known:['HAN','PAR'],
         info:'Империя на перекрёстке четырёх цивилизаций: здесь Будду впервые изобразили в человеческом облике, монеты чеканили с греческими буквами, а караваны шли из Рима, Парфии и Хань. Кушаны умели торговать не только товаром, но и идеями — самым дорогим грузом древности.' },
     
       { id:'HAN', tape:'漢', candidates:['han'],
         eras:{
           bc200:{ name:'Империя Хань', pop:'≈ 40 млн душ', area:'≈ 4 млн км²' },
           bc1:  { name:'Империя Хань', pop:'≈ 57 млн душ', area:'≈ 6 млн км²' },
           ad200:{ name:'Империя Хань', pop:'≈ 50 млн душ', area:'≈ 5,5 млн км²' }
         },
         flag:{ bg:'#9c1f2e', sym:'🐉' }, coat:{ t:'🐉', bg:'#7c1622' },
         known:['PAR','KUS','ROM'],
         info:'Империя, где перепись населения вели точнее любых чартов: в год 2 чиновники насчитали 57 миллионов душ. Отсюда стартовал Шёлковый путь, здесь изобретали бумагу, а чиновники сдавали экзамены, как финальный раунд баттла. На западе о Хань говорили как о земле, где шёлк ценится громче золота.' },
     
       { id:'HEL', tape:'ΕΛΛΑΣ', candidates:['athens','athènes','sparta','sparte','corinth','corinthe','thebes','thèbes'],
         eras:{
           bc500:{ name:'Полисы Эллады', pop:'≈ 300 тыс. свободных афинян', area:'≈ 2,5 тыс. км² Аттики' },
           bc323:{ name:'Полисы Эллады', pop:'≈ 250 тыс. афинян', area:'≈ 2,5 тыс. км² Аттики' }
         },
         flag:{ bg:'#1f4e8c', sym:'🏛️' }, coat:{ t:'🏛️', bg:'#173c6e' },
         known:['PER','MAC','CAR','EGY'],
         info:'Города-государства, где всё решало собрание граждан, а мрамор резали так, как нигде больше в мире. Афинские триеры гребли в такт, как метроном, философы спорили до хрипоты, а драматурги устраивали премьеры жарче любого дисса. Маленькие города, которые дали миру больше слов, чем любая империя.' },
     
       { id:'QIN', tape:'秦', candidates:['qin'],
         eras:{
           bc500:{ name:'Царство Цинь', pop:'≈ 4 млн воинов и пахарей', area:'≈ 300 тыс. км²' },
           bc323:{ name:'Царство Цинь', pop:'≈ 5 млн воинов и пахарей', area:'≈ 400 тыс. км²' }
         },
         flag:{ bg:'#141414', sym:'秦', text:true }, coat:{ t:'⚔️', bg:'#0d0d0d' },
         known:['CHU'],
         info:'Самое западное и самое суровое из Сражающихся царств: дисциплина вместо речей, закон вместо обещаний. Колесницы и арбалеты Цинь делали своё дело молча, и именно это царство позже соберёт Поднебесную в одну империю и стандартизирует даже иероглифы. Самый строгий продюсер древнего Китая.' },
     
       { id:'CHU', tape:'楚', candidates:['chu'],
         eras:{
           bc500:{ name:'Царство Чу', pop:'≈ 8 млн душ', area:'≈ 1 млн км²' },
           bc323:{ name:'Царство Чу', pop:'≈ 8 млн душ', area:'≈ 1 млн км²' }
         },
         flag:{ bg:'#7a2f14', sym:'楚', text:true }, coat:{ t:'🔥', bg:'#5e230e' },
         known:['QIN'],
         info:'Огромное южное царство с собственным характером: здесь почитали феникса, слагали стихи и воевали так же широко, как жили. Чу долго считали полудикарём, пока оно не доказало, что его бронза и дух стоят любой родословной. Песни Чу до сих пор звучат в китайской поэзии.' }
     ];

  /* ---- стили стран ---- */
  const ST_BASE  = { fillColor:'#211c10', fillOpacity:.95, color:'#6e5c2e', weight:.5, opacity:.8 };
  const ST_EMP   = { fillColor:'#3a2c12', fillOpacity:.96, color:'#d7b45e', weight:.9 };
  const ST_HOVER = { fillColor:'#4a3814', fillOpacity:1,   color:'#f2d488', weight:1.5 };
  const ST_SEL   = { fillColor:'#e9b23c', fillOpacity:1,   color:'#fff3d6', weight:2 };
  const ST_KNOWN = { fillColor:'#8a6a1e', fillOpacity:.96, color:'#f2d488', weight:1.3 };
  const ST_DIM   = { fillColor:'#151109', fillOpacity:.7,  color:'#3d331c', weight:.4 };

  const map = L.map('map', { minZoom:1.3, maxZoom:6, zoomControl:false,
    attributionControl:false, worldCopyJump:true, scrollWheelZoom:false });
  L.control.zoom({ position:'bottomright' }).addTo(map);
  map.fitWorld();

  const dom = $('#map'), card = $('#ccard'), veil = $('#veil');
  const veilShow = v => veil.classList.toggle('show', v);
  dom.addEventListener('mouseenter', () => map.scrollWheelZoom.enable());
  dom.addEventListener('mouseleave', () => map.scrollWheelZoom.disable());

  let curEra = 'bc200', sel = null, geoLayer = null, worldB = null;
  let registry = [], present = {};
  const cache = {};

  const propsName = p => (p && (p.Name ?? p.name ?? p.NAME)) || '';

  /* матчим фичи по именам из GeoJSON (англ./фр. варианты) */
  function matchEntry(nmRaw, eraKey) {
    const nm = (nmRaw || '').toLowerCase();
    if (!nm) return null;
    for (const e of EMPIRES) {
      if (!e.eras[eraKey]) continue;
      for (const c of e.candidates) {
        const ok = c.length <= 3
          ? new RegExp('\\b' + c + '\\b').test(nm)
          : nm.includes(c);
        if (ok) return e;
      }
    }
    return null;
  }

  const styleFor = id => !sel ? (id ? ST_EMP : ST_BASE)
    : id === sel ? ST_SEL
    : present[sel] && present[sel].entry.known.includes(id) && present[id] ? ST_KNOWN
    : ST_DIM;

  function restyle() {
    registry.forEach(r => r.layer.setStyle(styleFor(r.empId)));
    if (sel && present[sel]) present[sel].layers.forEach(l => l.bringToFront());
  }

  /* ---- карточка державы ---- */
  function renderCard(id) {
    const e = present[id].entry, d = e.eras[curEra] || {};
    const known = e.known.filter(k => present[k]).map(k => {
      const ke = present[k].entry, kd = ke.eras[curEra] || {};
      return `<button class="chip chip-xs" data-emp="${k}"><b>${k}</b> ${kd.name || ke.name}</button>`;
    }).join('') || '<span class="chip chip-xs">никого — они и есть весь мир</span>';

    card.innerHTML =
      `<div class="ccard-tape"><span>${e.tape}</span><span>✦ ${ERAS[curEra].year}</span></div>
       <div class="ccard-top">
         <div class="ccard-flag" style="background:${e.flag.bg};color:${e.flag.fg || '#f2d488'}">
           ${e.flag.text
             ? `<span class="ftxt">${e.flag.sym}</span>`
             : `<span class="fsym">${e.flag.sym}</span>`}
         </div>
         <div class="ccard-coat" style="--coat:${e.coat.bg}">${e.coat.t}</div>
       </div>
       <h3 class="ccard-name">${d.name || e.name}</h3>
       <dl class="ccard-stats">
         <div><dt>Население</dt><dd>${d.pop || e.pop || '—'}</dd></div>
         <div><dt>Площадь</dt><dd>${d.area || e.area || '—'}</dd></div>
       </dl>
       <p class="ccard-info">${e.info}</p>
       <div class="ccard-known"><p>Известный им мир</p><div class="chips">${known}</div></div>
       <div class="ccard-actions">
         <button class="btn btn-line btn-mini" data-close><span>↺ Вся карта</span></button>
       </div>`;
  }
  card.addEventListener('click', ev => {
    if (ev.target.closest('[data-close]')) return deselect();
    const c = ev.target.closest('[data-emp]');
    if (c && present[c.dataset.emp]) select(c.dataset.emp);
  });

  /* ---- выбор / снятие выбора ---- */
  function select(id) {
    if (!present[id]) return;
    sel = id;
    restyle();
    map.flyToBounds(present[id].bounds, { padding:[60,60], maxZoom:3.6, duration:.9 });
    renderCard(id); card.classList.add('open');
    log('map:select:' + id + '@' + curEra);
  }
  function deselect() {
    sel = null;
    restyle();
    if (worldB) map.flyToBounds(worldB, { padding:[12,12], duration:.9 });
    card.classList.remove('open');
    log('map:reset');
  }

  /* ---- чипы держав текущей эпохи ---- */
  function renderChips() {
    const el = $('#chips'); el.innerHTML = '';
    Object.keys(present)
      .sort((a, b) => {
        const na = (present[a].entry.eras[curEra] || {}).name || present[a].entry.name;
        const nb = (present[b].entry.eras[curEra] || {}).name || present[b].entry.name;
        return na.localeCompare(nb, 'ru');
      })
      .forEach(id => {
        const e = present[id].entry, d = e.eras[curEra] || {};
        const b = document.createElement('button');
        b.className = 'chip';
        b.innerHTML = `<b>${id}</b> ${d.name || e.name}`;
        b.onclick = () => sel === id ? deselect() : select(id);
        el.appendChild(b);
      });
  }

  /* ---- эпохи ---- */
  function renderErasUI() {
    ERA_ORDER.forEach(k => {
      const b = eraRow.querySelector(`[data-era="${k}"]`);
      b.classList.toggle('active', k === curEra);
    });
    const n = Object.keys(present).length;
    $('#eraNote').textContent = ERAS[curEra].note + ' · держав на карте: ' + n;
  }
  const eraRow = $('#eraRow');
  ERA_ORDER.forEach(k => {
    const b = document.createElement('button');
    b.className = 'era-btn'; b.dataset.era = k; b.type = 'button';
    b.innerHTML = `<b>${ERAS[k].year}</b><span>${ERAS[k].label}</span>`;
    b.onclick = () => { if (k === curEra) return; curEra = k; loadEra(k); log('era:' + k); };
    eraRow.appendChild(b);
  });

  /* ---- сборка карты эпохи ---- */
  function build(eraKey, geo) {
    if (geoLayer) geoLayer.remove();
    sel = null; registry = []; present = {};
    card.classList.remove('open');

    geoLayer = L.geoJSON(geo, {
      style: ST_BASE,
      onEachFeature: (f, l) => {
        const e = matchEntry(propsName(f.properties), eraKey);
        registry.push({ layer: l, empId: e ? e.id : null });
        if (e) {
          present[e.id] ??= { entry: e, layers: [], bounds: null };
          const rec = present[e.id];
          rec.layers.push(l);
          rec.bounds = rec.bounds ? rec.bounds.extend(l.getBounds()) : l.getBounds();
          l.setStyle(ST_EMP);
          l.on('mouseover', () => { if (!sel) { l.setStyle(ST_HOVER); l.bringToFront(); } });
          l.on('mouseout',  () => l.setStyle(styleFor(e.id)));
          l.on('click', () => sel === e.id ? deselect() : select(e.id));
        } else {
          l.on('mouseover', () => { if (!sel) l.setStyle({ color:'#8a743a', weight:1 }); });
          l.on('mouseout',  () => l.setStyle(ST_BASE));
          l.on('click', () => toast('Эти земли вне нашего сюжета — листай эпоху дальше'));
        }
      }
    }).addTo(map);

    worldB = geoLayer.getBounds();
    map.fitBounds(worldB, { padding:[12,12] });
    renderErasUI(); renderChips();
  }

  async function loadEra(key) {
    veilShow(true);
    try {
      cache[key] ??= await fetch(GEO_BASE + ERAS[key].file)
        .then(r => { if (!r.ok) throw new Error(); return r.json(); });
      build(key, cache[key]);
    } catch (err) {
      toast('Не удалось загрузить эпоху — проверь интернет');
    }
    veilShow(false);
  }

  loadEra(curEra);
  log('page:map-opened');
})();