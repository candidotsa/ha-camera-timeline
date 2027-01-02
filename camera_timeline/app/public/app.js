// Made by AI (Claude)
'use strict';
const WORDS = {
	en: { prev: 'Previous motion', back: 'Back 10 seconds', play: 'Play', pause: 'Pause', fwd: 'Forward 10 seconds', next: 'Next motion', speed: 'Speed',
		sound: 'Sound', save: 'Download this video', full: 'Full screen', live: 'Live', pday: 'Previous day', nday: 'Next day', day: 'Day', recorded: 'Recorded',
		movement: 'Motion', line: 'Recording timeline', nothing: 'Nothing recorded on this day.', gap: 'Nothing recorded at this time.', recording: 'Recording',
		gone: 'The camera has already deleted this video.', unreachable: 'The camera is not responding.', password: 'The camera rejected the username or password. Check the app configuration.',
		answer: "The camera sent a response this app doesn't understand.", failed: "Couldn't get the video from the camera.", codec: "This browser can't play this video. If the camera records in H.265, switch it to H.264.",
		nocams: 'No cameras yet. Add them in the app configuration in Home Assistant.', noname: 'No live view: go2rtc has no stream called "{live}". In the app configuration, set "{field}" to one of these: {names}', card: 'card', copy: 'copy', copied: 'Copied', up: 'Up', down: 'Down', left: 'Left', right: 'Right', move: "The camera didn't move.", mic: 'Hold to talk', talk: 'Talk now, then let go.', hold: 'Keep holding the button while you talk.', sending: 'Sending…', sent: 'The camera is playing it.', busy: 'The camera is still playing. Try again in a moment.', speaker: "The camera didn't play it. Check that its speaker is on in yi-hack.", voice: "Your recording couldn't be used.", nomic: "The browser didn't allow access to the microphone.", https: 'The microphone only works when Home Assistant is opened over https.', quality: 'Quality', high: 'High', low: 'Low', qauto: 'Low on mobile data, high on Wi-Fi', no: 'There are no cameras for you here. An administrator can add you to the users in the app configuration.', unknown: "Home Assistant didn't say who you are, so no cameras are shown. An administrator can see why in the app log.", nologin: 'No live view: go2rtc asks for a username and password. Fill in "go2rtc username" and "go2rtc password" in the app configuration.', nolive: "No live view: go2rtc isn't responding, or doesn't know this camera.",
		damaged: 'This video is damaged.', nomove: 'No more motion found.', disk: 'Disk', free: 'free', missing: "The disk for the copies isn't connected. The videos are still on the cards.",
		system: "The copy folder is on Home Assistant's own disk, so nothing is copied.", app: 'The app is not responding. Retrying…' },
	pt: { prev: 'Movimento anterior', back: 'Recuar 10 segundos', play: 'Reproduzir', pause: 'Pausar', fwd: 'Avançar 10 segundos', next: 'Movimento seguinte', speed: 'Velocidade',
		sound: 'Som', save: 'Guardar este vídeo', full: 'Ecrã inteiro', live: 'Direto', pday: 'Dia anterior', nday: 'Dia seguinte', day: 'Dia', recorded: 'Gravado',
		movement: 'Movimento', line: 'Hora da gravação', nothing: 'Nada gravado neste dia.', gap: 'Nada gravado a esta hora.', recording: 'Gravação',
		gone: 'A câmara já apagou este vídeo.', unreachable: 'A câmara não responde.', password: 'A câmara recusou o utilizador ou a palavra-passe. Verifica a configuração da app.',
		answer: 'A câmara deu uma resposta que esta app não entende.', failed: 'Não foi possível trazer o vídeo da câmara.', codec: 'Este browser não consegue abrir este vídeo. Se a câmara gravar em H.265, muda-a para H.264.',
		nocams: 'Ainda não há câmaras. Junta-as na configuração da app, no Home Assistant.', noname: 'Sem imagem em direto: o go2rtc não tem "{live}". Na configuração da app, põe em "{field}" um destes nomes: {names}', card: 'cartão', copy: 'cópia', copied: 'Copiado', up: 'Cima', down: 'Baixo', left: 'Esquerda', right: 'Direita', move: 'A câmara não se mexeu.', mic: 'Carrega sem largar para falar', talk: 'Fala agora e larga no fim.', hold: 'Carrega sem largar enquanto falas.', sending: 'A enviar…', sent: 'A câmara está a reproduzir.', busy: 'A câmara ainda está a reproduzir. Tenta daqui a pouco.', speaker: 'A câmara não reproduziu. Vê no yi-hack se o altifalante está ligado.', voice: 'Não foi possível usar a gravação da tua voz.', nomic: 'O browser não deu acesso ao microfone.', https: 'O microfone só funciona quando abres o Home Assistant por https.', quality: 'Qualidade', high: 'Alta', low: 'Baixa', qauto: 'Baixa em dados móveis, alta em Wi-Fi', no: 'Não tens câmaras aqui. Um administrador pode juntar o teu nome aos utilizadores, na configuração da app.', unknown: 'O Home Assistant não disse quem és, por isso não aparecem câmaras. Um administrador pode ver a razão no registo da app.', nologin: 'Sem imagem em direto: o go2rtc pede utilizador e palavra-passe. Preenche "Utilizador do go2rtc" e "Palavra-passe do go2rtc" na configuração da app.', nolive: 'Sem imagem em direto: o go2rtc não responde ou não conhece esta câmara.',
		damaged: 'Este vídeo está estragado.', nomove: 'Não encontrei mais movimento.', disk: 'Disco', free: 'livres', missing: 'O disco das cópias não está ligado. Os vídeos continuam nos cartões.',
		system: 'A pasta das cópias está no disco do próprio Home Assistant, por isso nada é copiado.', app: 'A app não responde. A tentar de novo…' },
};
const lang = (navigator.languages || [navigator.language]).some(l => /^pt/i.test(l)) ? 'pt' : 'en';
// without Home Assistant, some of them are others
const ALONE = {
	en: { nocams: 'No cameras yet. Add them in config.yaml.', https: 'The microphone only works when this page is opened over https.', no: 'There are no cameras for you here. They are chosen in config.yaml.', leave: 'Sign out', nolive: "No live view: go2rtc isn't responding, or the camera's RTSP is off.", password: 'The camera rejected the username or password. Check config.yaml.' },
	pt: { nocams: 'Ainda não há câmaras. Junta-as no config.yaml.', https: 'O microfone só funciona quando abres esta página por https.', no: 'Não tens câmaras aqui. Escolhem-se no config.yaml.', leave: 'Sair', nolive: 'Sem imagem em direto: o go2rtc não responde ou a câmara tem o RTSP desligado.', password: 'A câmara recusou o utilizador ou a palavra-passe. Verifica o config.yaml.' },
};
const T = k => (S.name && ALONE[lang][k]) || WORDS[lang][k] || k;
const $ = id => document.getElementById(id);
const ZOOMS = [[86400, '24 h'], [21600, '6 h'], [3600, '1 h'], [600, '10 min']];
const SPEEDS = [1, 2, 4, 8];

const S = { cams: [], cam: null, day: null, clips: [], bars: [], moves: [], copies: [], at: 0, want: false, speed: 1, zoom: 21600, clip: null, live: false, muted: false, zone: 'UTC', ask: 0, repair: new Set(), nosmall: new Set(), quality: 'auto' };
let front = $('a'), rear = $('b'), offset = 0;
const remember = (k, v) => { try { if (v === undefined) return localStorage.getItem('ct-' + k); localStorage.setItem('ct-' + k, v); } catch { return null; } };

// times are always the ones of Home Assistant, wherever the person is
const parts = (t, o) => new Intl.DateTimeFormat(lang === 'pt' ? 'pt-PT' : 'en-GB', { timeZone: S.zone, hourCycle: 'h23', ...o }).format(t * 1000);
const clock = (t, s = true) => parts(t, { hour: '2-digit', minute: '2-digit', ...(s && { second: '2-digit' }) });
const dayOf = t => new Intl.DateTimeFormat('en-CA', { timeZone: S.zone, year: 'numeric', month: '2-digit', day: '2-digit' }).format(t * 1000);
const now = () => Date.now() / 1000 + offset;
const shift = (day, n) => { const d = new Date(day + 'T12:00:00Z'); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10); };

async function api(path) {
	const r = await fetch('api/' + path);
	if (r.status === 401) location.replace('login');
	if (!r.ok) throw new Error(r.status);
	return r.json();
}

// ---- the list of the day -----------------------------------------------------

const find = t => S.clips.findIndex(c => t >= c.start && t < c.start + c.length);
const fresh = t => { const c = S.clips.at(-1); return !!c && t >= c.start + c.length && now() - c.start - c.length < 240; };
const following = t => S.clips.findIndex(c => c.start + c.length > t);

// The timeline does not stop at midnight: the day on the screen and the ones beside it
// are one list, and the date follows the line.
const days = new Map(), coming = new Set();
const loaded = t => [...days.values()].some(d => t >= d.start && t < d.end);
const oldest = () => Math.min(S.start || Infinity, S.cam?.first ?? Infinity);

function marks(d, clips) {
	const all = [...clips.filter(c => c.moved).map(c => [c.start, c.start + c.length]), ...d.movement].sort((a, b) => a[0] - b[0]), out = [];
	for (const m of all) { const l = out.at(-1); if (l && m[0] <= l[1] + 5) l[1] = Math.max(l[1], m[1]); else out.push([...m]); }
	return out;
}
const clipsOf = d => d.clips.map(([id, start, length, moved, copied]) => ({ id, start, length, moved, copied }));

function join() {
	const list = [-1, 0, 1].map(n => days.get(shift(S.day, n))).filter(Boolean);
	S.start = list[0]?.start ?? S.start; S.end = list.at(-1)?.end ?? S.end; S.zero = days.get(S.day)?.start ?? S.start;
	S.clips = list.flatMap(clipsOf);
	// each video ends where the next begins
	S.clips.forEach((c, i) => { const n = S.clips[i + 1]; if (n && c.start + c.length > n.start) c.length = Math.max(1, n.start - c.start); });
	S.moves = marks({ movement: list.flatMap(d => d.movement) }, S.clips);
	S.bars = [];
	for (const c of S.clips) { const l = S.bars.at(-1), e = c.start + c.length; if (l && c.start <= l[1] + 2) l[1] = e; else S.bars.push([c.start, e]); }
	S.copies = [];
	for (const c of S.clips) if (c.copied) { const l = S.copies.at(-1), e = c.start + c.length; if (l && c.start <= l[1] + 2) l[1] = e; else S.copies.push([c.start, e]); }
	$('copied').hidden = !S.copies.length;
	if (S.clip) S.clip = S.clips.find(c => c.id === S.clip.id) || S.clip;
}

const fetchDay = (cam, day) => api(`day?cam=${cam.key}&date=${day}`);

// the date of the moment in the middle, and the days that can be seen around it
function follow(at) {
	if (!S.cam || !S.day || S.opening) return;
	const day = dayOf(at);
	if (day !== S.day) {
		S.day = day; $('date').value = day;
		for (const d of days.keys()) if (d < shift(day, -1) || d > shift(day, 1)) days.delete(d);
		join();
	}
	const far = S.zoom / 2 + 3600, first = dayOf(Math.max(at - far, oldest())), last = dayOf(Math.min(at + far, now()));
	for (const d of new Set([day, first, last])) {
		const cam = S.cam, ask = S.ask, key = `${cam.key} ${d}`;
		if (days.has(d) || coming.has(key) || d < first || d > last) continue;
		coming.add(key);
		fetchDay(cam, d).then(data => {
			coming.delete(key);
			if (ask !== S.ask || cam.key !== S.cam.key || d < shift(S.day, -1) || d > shift(S.day, 1)) return;
			days.set(d, data); join(); draw();
		}, () => setTimeout(() => coming.delete(key), 5000));
	}
}

async function openDay(day, at, exact = false) {
	const ask = ++S.ask;
	stopLive();
	S.opening = true; S.day = day; $('date').value = day;
	hold(); busy(true); say('');
	let d;
	try { d = await fetchDay(S.cam, day); } catch { if (ask === S.ask) { S.opening = false; busy(false); say(T('app')); } return; }
	if (ask !== S.ask) return;
	S.opening = false; busy(false);
	S.clip = null; days.clear(); days.set(day, d); join();
	if (!S.clips.length) { S.at = Math.max(S.start, Math.min(at ?? S.start + 43200, S.end - 1, Math.max(S.start, now()))); say(S.cam.error ? T(WORDS.en[S.cam.error] ? S.cam.error : 'failed') : T('nothing')); draw(); return; }
	seek(Math.max(S.start, Math.min(at ?? S.clips.at(-1).start, S.end - 1)), exact);
}

async function refresh() {
	try {
		const s = await api('state');
		offset = s.now - Date.now() / 1000; S.zone = s.zone;
		const known = S.cams.map(c => c.key).join();
		S.cams = s.cameras; S.why = s.why; S.name = s.name;
		$('leave').hidden = !s.name; if (s.name) $('leave').textContent = `${T('leave')} (${s.name})`;
		if (S.cam) S.cam = S.cams.find(c => c.key === S.cam.key) || S.cam;
		if (known !== S.cams.map(c => c.key).join()) buttons();
		icons();
		[...$('cams').children].forEach((b, i) => { b.classList.toggle('bad', !!S.cams[i].error); b.title = S.cams[i].error ? T(WORDS.en[S.cams[i].error] ? S.cams[i].error : 'failed') : ''; });
		const g = n => (n / 1e9).toLocaleString(lang, { maximumFractionDigits: n < 1e10 ? 1 : 0 }) + ' GB';
		$('diskline').textContent = !s.disk ? '' : s.disk.error ? T(s.disk.error) : `${T('disk')}: ${g(s.disk.videos)} (${g(s.disk.free)} ${T('free')})`;
		// today, and the day that has just ended
		for (const day of new Set([dayOf(now() - 300), dayOf(now())])) {
			if (!S.cam || S.live || S.opening || !days.has(day)) continue;
			const ask = S.ask, empty = !S.clips.length, d = await fetchDay(S.cam, day);
			if (ask === S.ask && days.has(day)) { days.set(day, d); join(); if (empty && S.clips.length) { say(''); seek(S.clips.at(-1).start); }
				// what was missing has arrived
				else if (!S.clip && !drag && find(S.at) >= 0) seek(S.at);
				draw(); }
		}
		return true;
	} catch { return false; }
}

// ---- playing -----------------------------------------------------------------

const busy = on => { $('busy').hidden = !on; };
const say = m => { $('note').textContent = m; };
const url = c => `api/clip/${c.id}.mp4${small() && !S.nosmall.has(S.cam.key) ? '?small' : S.repair.has(S.cam.key) ? '?repaired' : ''}`;

// on mobile data, the small picture; not all the phones say which network they use
const net = navigator.connection;
const mobile = () => !!net && (net.type === 'cellular' || net.saveData || (!['wifi', 'ethernet'].includes(net.type) && /2g|3g/.test(net.effectiveType || '')));
const small = () => S.quality === 'low' || (S.quality === 'auto' && mobile());
let was = null;
function quality() {
	const q = $('quality');
	q.textContent = S.quality === 'auto' ? 'Auto' : T(S.quality);
	q.title = `${T('quality')}: ${S.quality === 'auto' ? T('qauto') : T(S.quality)}`; q.setAttribute('aria-label', q.title);
	const before = was; was = small();
	if (before === null || before === was || !S.cam) return;
	if (S.live) { stopLive(); goLive(); return; }
	unload(rear);
	if (S.clip) { const t = S.at; hold(); unload(front); seek(t); }
}
function hold() { for (const v of [front, rear]) v.pause(); }
function load(v, c) { if (v.dataset.id === String(c.id)) return; v.dataset.id = c.id; v.src = url(c); v.load(); }
function unload(v) { delete v.dataset.id; v.removeAttribute('src'); v.load(); }

function seek(t, exact = true) {
	stopLive();
	t = Math.max(oldest(), Math.min(t, Math.max(now(), S.start)));
	if (!loaded(t)) { S.at = t; openDay(dayOf(t), t, exact); return; }
	// a day that was still coming is no longer wanted
	if (S.opening) { S.opening = false; S.ask++; busy(false); follow(t); }
	let i = find(t);
	if (i < 0 && !exact) { i = following(t); if (i >= 0) t = S.clips[i].start; }
	// the last minute or two is not in the list yet, and each camera has its own
	// delay: the newest video is better than nothing
	if (i < 0 && fresh(t)) { i = S.clips.length - 1; t = S.clips[i].start; }
	S.at = t;
	if (i < 0) { hold(); S.clip = null; busy(false); say(T(S.clips.length ? 'gap' : 'nothing')); draw(); return; }
	const c = S.clips[i];
	say('');
	if (rear.dataset.id === String(c.id)) swap();
	S.clip = c;
	if (front.dataset.id !== String(c.id)) load(front, c);
	busy(front.readyState < 2);
	place();
	draw();
}

function place() {
	const c = S.clip;
	if (!c || front.readyState < 1 || front.dataset.id !== String(c.id)) return;
	const real = front.duration;
	if (isFinite(real) && real > 0 && real < c.length) c.length = real;
	const to = Math.min(Math.max(0, S.at - c.start), Math.max(0, (real || c.length) - 0.1));
	if (Math.abs(front.currentTime - to) > 0.3) front.currentTime = to;
	front.playbackRate = S.speed; front.muted = S.muted;
	// phones show nothing until a video plays: play it for a moment
	if (!S.want && front.readyState < 2) { const v = front; v.muted = true; v.play().then(() => { v.muted = S.muted; if (!S.want) { v.pause(); v.currentTime = to; } }).catch(() => {}); }
	if (S.want) front.play().catch(e => { if (e.name === 'NotAllowedError') { front.muted = S.muted = true; icons(); front.play().catch(() => {}); } });
}

function swap() {
	[front, rear] = [rear, front];
	front.hidden = false; rear.hidden = true; rear.pause();
}

async function failed(v) {
	if (v !== front || !S.clip || v.dataset.id !== String(S.clip.id)) { if (v !== front) delete v.dataset.id; return; }
	const c = S.clip;
	busy(false);
	const cam = S.cam, said = v.error?.message || '';
	delete v.dataset.id;
	v.pause(); busy(true);
	let r;
	try { r = await api(`why/${c.id}?said=${encodeURIComponent(said)}`); } catch (e) { r = { error: e.message === '404' ? 'gap' : 'app' }; }  // 404: the camera has deleted it
	if (S.clip !== c || S.cam !== cam) return;
	if (!r.error && small() && !S.nosmall.has(cam.key)) { S.nosmall.add(cam.key); seek(S.at); return; }
	// the picture may be good, and the file or its sound not
	if (!r.error && !S.repair.has(cam.key) && !/^(hvc1|hev1)/.test(r.tracks)) { S.repair.add(cam.key); seek(S.at); return; }
	busy(false);
	say(r.error ? T(WORDS.en[r.error] ? r.error : 'failed') : `${T('codec')} (${r.tracks}${said ? ' · ' + said.slice(0, 80) : ''})`);
	setPlay(false);
}

for (const v of [front, rear]) {
	v.addEventListener('loadedmetadata', () => { if (v === front) place(); });
	v.addEventListener('waiting', () => { if (v === front && !S.live) busy(true); });
	for (const e of ['playing', 'canplay', 'seeked']) v.addEventListener(e, () => { if (v === front) busy(false); });
	v.addEventListener('error', () => { if (v.dataset.id) failed(v); });
	// without the picture some browsers still play the sound
	v.addEventListener('loadeddata', () => { if (v === front && v.dataset.id && !v.videoWidth) failed(v); });
	v.addEventListener('ended', () => { if (v === front) onward(); });
	v.addEventListener('timeupdate', () => {
		if (v !== front || S.live || !S.clip || v.dataset.id !== String(S.clip.id) || v.seeking || drag) return;
		S.at = S.clip.start + v.currentTime;
		// the next one comes from the camera while this one plays
		const n = S.clips[S.clips.indexOf(S.clip) + 1];
		if (S.want && n && n.start - S.clip.start - S.clip.length < 5) load(rear, n);
		draw();
	});
}

function onward() {
	const i = S.clips.indexOf(S.clip), n = S.clips[i + 1];
	if (n) { seek(n.start); return; }
	if (S.day < dayOf(now())) { openDay(shift(S.day, 1), null).then(() => { if (S.clips.length) seek(S.clips[0].start); }); return; }
	// the last minute is still being recorded
	setPlay(false);
	if (S.cam.live) goLive();
}

function setPlay(on) {
	S.want = on;
	if (on) { if (S.clip) { if (front.dataset.id !== String(S.clip.id)) seek(S.at); else place(); } else seek(S.at, false); } else hold();
	icons();
}

function icons() {
	$('picon').setAttribute('d', S.want ? 'M7 5h4v14H7zM13 5h4v14h-4z' : 'M8 5v14l11-7z');
	$('play').title = T(S.want ? 'pause' : 'play'); $('play').setAttribute('aria-label', $('play').title);
	$('sicon').setAttribute('d', 'M4 9v6h4l5 4V5L8 9z' + (S.muted ? 'M16 9l1.4-1.4L22 12.2l-1.4 1.4zM20.6 7.6L22 9l-4.6 4.6-1.4-1.4z' : 'M15.5 8.5a5 5 0 010 7l1.4 1.4a7 7 0 000-9.8z'));
	$('sound').setAttribute('aria-pressed', !S.muted);
	$('speed').textContent = S.speed + '×';
	$('live').setAttribute('aria-pressed', S.live);
	$('screen').classList.toggle('live', S.live);
	$('pad').hidden = !S.live || !S.cam?.ptz; $('mic').hidden = !S.live || !S.cam?.talk;
}

// ---- live, from go2rtc -------------------------------------------------------

let socket = null;
function stopLive() {
	if (!S.live) return;
	S.live = false; endTalk(false); closeMic(); say('');
	socket?.close(); socket = null;
	const v = $('l'); v.pause(); v.removeAttribute('src'); v.srcObject = null; v.load(); v.hidden = true;
	front.hidden = false;
	icons();
}

function goLive() {
	if (!S.cam?.live || S.live) return;
	hold(); S.want = false; S.live = true; S.ask++; S.opening = false;
	const v = $('l'), Source = window.ManagedMediaSource || window.MediaSource;
	front.hidden = true; v.hidden = false; v.muted = S.muted; busy(true); say(''); icons(); draw();
	let reason = '', names = null;
	const fail = () => { if (S.live && ws === socket) { busy(false); say(names ? T('noname').replace('{live}', () => names.live).replace('{field}', () => names.field).replace('{names}', () => names.names) : reason === 'login' ? T('nologin') : T('nolive') + (reason ? ` (${reason})` : '')); } };
	const base = new URL(`api/live?cam=${S.cam.key}${small() ? '&small' : ''}`, location.href); base.protocol = base.protocol.replace('http', 'ws');
	const ws = socket = new WebSocket(base);
	if (!Source) { fail(); return; }
	ws.binaryType = 'arraybuffer';
	const ms = new Source(); let buffer = null; const queue = []; let bytes = 0;
	if (window.ManagedMediaSource) { v.disableRemotePlayback = true; v.srcObject = ms; } else v.src = URL.createObjectURL(ms);
	const push = () => {
		if (!buffer || buffer.updating || ws !== socket) return;
		try {
			if (queue.length) { const d = queue.shift(); bytes -= d.byteLength; buffer.appendBuffer(d); return; }
			const r = buffer.buffered;
			if (r.length) {
				const end = r.end(r.length - 1);
				if (end - r.start(0) > 40) { buffer.remove(0, end - 20); return; }
				if (end - v.currentTime > 4 || v.currentTime < r.start(0)) v.currentTime = Math.max(r.start(0), end - 0.7);
			}
		} catch { fail(); }
	};
	const opened = new Promise(r => ms.addEventListener('sourceopen', r, { once: true }));
	const codecs = ['avc1.640029', 'avc1.64002A', 'avc1.640033', 'hvc1.1.6.L153.B0', 'mp4a.40.2', 'mp4a.40.5', 'flac', 'opus'].filter(c => Source.isTypeSupported(`video/mp4; codecs="${c}"`)).join();
	ws.onopen = async () => { await opened; if (ws === socket) ws.send(JSON.stringify({ type: 'mse', value: codecs })); };
	ws.onmessage = e => {
		if (ws !== socket) return;
		if (typeof e.data === 'string') {
			const m = JSON.parse(e.data);
			if (m.type === 'mse') { try { buffer = ms.addSourceBuffer(m.value); buffer.mode = 'segments'; buffer.addEventListener('updateend', push); push(); } catch { fail(); } } else if (m.type === 'error') { if (m.names) names = m; reason = String(m.value).replace(/\/\/[^/@\s]*@/g, '//').slice(0, 120); fail(); }
			return;
		}
		if ((bytes += e.data.byteLength) > 2e7) { ws.close(); return; }
		queue.push(e.data); push();
		if (v.paused) v.play().catch(err => { if (err.name === 'NotAllowedError') { v.muted = S.muted = true; icons(); v.play().catch(() => {}); } });
	};
	v.onplaying = () => { busy(false); };
	ws.onclose = fail;
}

// ---- moving the camera and talking to it, while live ------------------------

const brief = m => { say(m); setTimeout(() => { if ($('note').textContent === m) say(''); }, 3000); };
const post = async (path, body) => { const r = await fetch('api/' + path, { method: 'POST', body }); if (!r.ok) throw new Error(r.status); return r.json(); };
// a press that lasts goes on step by step, so a lost connection never leaves the camera turning
function whileHeld(b, start, end) {
	b.addEventListener('pointerdown', e => { if (e.button) return; e.preventDefault(); b.focus(); b.setPointerCapture(e.pointerId); start(); });
	for (const n of ['pointerup', 'pointercancel', 'lostpointercapture']) b.addEventListener(n, end);
	b.addEventListener('keydown', e => { if (e.key === ' ' || e.key === 'Enter') { e.preventDefault(); if (!e.repeat) start(); } });
	b.addEventListener('keyup', e => { if (e.key === ' ' || e.key === 'Enter') { e.preventDefault(); end(); } });
	b.addEventListener('blur', end);
	b.addEventListener('contextmenu', e => e.preventDefault());
}
let turning = null;
for (const b of $('pad').children) whileHeld(b, async () => {
	const me = turning = {}, cam = S.cam;
	do {
		let r;
		try { r = await post(`move?cam=${cam.key}&dir=${b.dataset.t}`); } catch { r = { error: 'app' }; }
		if (r.error) { brief(T(WORDS.en[r.error] ? r.error : 'move')); break; }
	} while (turning === me && S.live && S.cam === cam);
}, () => { turning = null; });

let mic = null, talking = null, micTimer = 0;
function closeMic() { clearTimeout(micTimer); mic?.getTracks().forEach(t => t.stop()); mic = null; }
async function startTalk() {
	if (talking) return;
	if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) { brief(T(isSecureContext ? 'nomic' : 'https')); return; }
	const me = talking = { cam: S.cam, parts: [], send: true };
	clearTimeout(micTimer);
	if (!mic) {
		let m;
		try { m = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true } }); } catch { if (talking === me) talking = null; brief(T('nomic')); return; }
		if (!S.live) { m.getTracks().forEach(t => t.stop()); if (talking === me) talking = null; return; }
		mic = m;
	}
	if (talking !== me) { micTimer = setTimeout(closeMic, 20000); brief(T('hold')); return; }
	const type = ['audio/webm;codecs=opus', 'audio/mp4', 'audio/ogg;codecs=opus'].find(t => MediaRecorder.isTypeSupported(t));
	const rec = me.rec = new MediaRecorder(mic, type ? { mimeType: type } : {});
	rec.ondataavailable = e => { if (e.data.size) me.parts.push(e.data); };
	rec.onstart = () => { me.at = Date.now(); if (talking === me) { $('mic').classList.add('on'); say(T('talk')); } };
	rec.onstop = () => sendTalk(me);
	$('l').muted = true;  // what the camera hears would come back
	rec.start();
	me.timer = setTimeout(() => endTalk(true), 14500);
}
function endTalk(send = true) {
	const me = talking;
	if (!me) return;
	talking = null; me.send = send; clearTimeout(me.timer);
	$('mic').classList.remove('on'); $('l').muted = S.muted;
	if (me.rec?.state === 'recording') me.rec.stop();
}
async function sendTalk(me) {
	clearTimeout(micTimer); micTimer = setTimeout(closeMic, 20000);
	if (!me.send || !S.live || S.cam.key !== me.cam.key) return;
	if (!me.at || Date.now() - me.at < 400) { brief(T('hold')); return; }
	say(T('sending'));
	let r;
	try { r = await post(`talk?cam=${me.cam.key}`, new Blob(me.parts, { type: 'application/octet-stream' })); } catch { r = { error: 'app' }; }
	if (S.live && !talking) brief(T(r.error ? (WORDS.en[r.error] ? r.error : 'speaker') : 'sent'));
}
whileHeld($('mic'), startTalk, () => endTalk());

// ---- the timeline ------------------------------------------------------------

const line = $('line'), pen = line.getContext('2d');
let drag = null;
const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();

function draw() {
	const w = line.clientWidth, h = line.clientHeight, k = devicePixelRatio || 1;
	if (!w) return;
	if (line.width !== Math.round(w * k) || line.height !== Math.round(h * k)) { line.width = Math.round(w * k); line.height = Math.round(h * k); }
	const at = S.live ? now() : S.at, left = at - S.zoom / 2;
	follow(at);
	const x = t => (t - left) / S.zoom * w;
	pen.setTransform(k, 0, 0, k, 0, 0); pen.clearRect(0, 0, w, h);
	const top = 30, tall = h - top - 12;
	if (S.start) {
		pen.fillStyle = css('--off'); pen.fillRect(Math.max(0, x(oldest())), top, Math.max(0, Math.min(w, x(now())) - Math.max(0, x(oldest()))), tall);
		const bars = (list, colour, y, tallness) => { pen.fillStyle = colour; for (const [a, b] of list) { const p = x(a), q = x(b); if (q > 0 && p < w) pen.fillRect(p, y, Math.max(1.5, q - p), tallness); } };
		bars(S.bars, css('--rec'), top, tall);
		bars(S.moves, css('--mov'), top, tall);
		bars(S.copies, css('--copy'), top + tall + 2, 4);
	}
	const step = S.zoom > 40000 ? 10800 : S.zoom > 10000 ? 3600 : S.zoom > 2000 ? 600 : 60;
	pen.font = '12px system-ui, sans-serif'; pen.textAlign = 'center';
	// from midnight, so that the marks are at whole hours in every time zone
	const zero = S.zero || 0;
	for (let t = zero + Math.ceil((left - zero) / step) * step; t < left + S.zoom; t += step) {
		// at midnight, the day that begins
		const text = clock(t, false), night = text === '00:00';
		pen.fillStyle = css(night ? '--soft' : '--line'); pen.fillRect(x(t), 22, night ? 2 : 1, h - 34);
		pen.fillStyle = css(night ? '--text' : '--soft'); if (x(t) > 20 && x(t) < w - 20) pen.fillText(night ? parts(t, { day: '2-digit', month: '2-digit' }) : text, x(t), 16);
	}
	pen.fillStyle = css('--text'); pen.fillRect(w / 2 - 1, 20, 2, h - 26);
	pen.beginPath(); pen.moveTo(w / 2 - 6, h - 1); pen.lineTo(w / 2 + 6, h - 1); pen.lineTo(w / 2, h - 9); pen.fill();
	$('when').textContent = S.start ? (S.live ? clock(now()) : `${parts(S.at, { day: '2-digit', month: '2-digit' })} ${clock(S.at)}`) : '';
	const seen = (S.live ? $('l') : front).videoHeight;
	$('tag').textContent = (S.live ? T('live') : S.clip ? `${T('recording')} · ${T(S.clip.copied ? 'copy' : 'card')}` : '') + (seen && (S.live || S.clip) ? ` · ${seen}p` : '');
	line.setAttribute('aria-valuenow', Math.round(at - S.zero || 0)); line.setAttribute('aria-valuetext', clock(at));
	line.setAttribute('aria-valuemin', 0); line.setAttribute('aria-valuemax', 86400);
	const save = $('save');
	if (S.clip && !S.live) { save.href = `api/clip/${S.clip.id}.mp4?download`; save.setAttribute('download', ''); save.removeAttribute('aria-disabled'); save.tabIndex = 0; } else { save.removeAttribute('href'); save.setAttribute('aria-disabled', 'true'); }
}

line.addEventListener('pointerdown', e => {
	if (!S.start || e.button) return;
	const from = S.live ? now() : S.at;
	line.setPointerCapture(e.pointerId);
	drag = { x: e.clientX, from, moved: false };
});
line.addEventListener('pointermove', e => {
	if (!drag) return;
	const d = e.clientX - drag.x;
	if (!drag.moved && Math.abs(d) < 5) return;
	if (!drag.moved) { drag.moved = true; stopLive(); hold(); say(''); }
	S.at = Math.max(oldest(), Math.min(drag.from - d / line.clientWidth * S.zoom, now()));
	draw();
});
const drop = e => {
	if (!drag) return;
	const d = drag; drag = null;
	if (e.type === 'pointercancel') { seek(d.moved ? S.at : d.from); return; }
	if (d.moved) seek(S.at);
	else { const r = line.getBoundingClientRect(); seek(Math.min(now(), d.from + ((e.clientX - r.left) / r.width - 0.5) * S.zoom)); }
};
line.addEventListener('pointerup', drop); line.addEventListener('pointercancel', drop);
line.addEventListener('wheel', e => { e.preventDefault(); const i = ZOOMS.findIndex(z => z[0] === S.zoom) + (e.deltaY < 0 ? 1 : -1); if (ZOOMS[i] && Date.now() - (S.wheel || 0) > 200) { S.wheel = Date.now(); setZoom(ZOOMS[i][0]); } }, { passive: false });
addEventListener('resize', draw);
matchMedia('(prefers-color-scheme: dark)').addEventListener('change', draw);

// ---- buttons -----------------------------------------------------------------

function setZoom(z) { S.zoom = z; remember('zoom', z); [...$('zoom').children].forEach((b, i) => b.setAttribute('aria-pressed', ZOOMS[i][0] === z)); draw(); }
function choose(c, at) {
	S.cam = c; remember('cam', c.key); S.clip = null; S.clips = []; S.bars = []; S.moves = []; S.copies = []; days.clear();
	stopLive(); unload(front); unload(rear);
	[...$('cams').children].forEach((b, i) => b.setAttribute('aria-pressed', S.cams[i].key === c.key));
	$('live').hidden = !c.live;
	return openDay(S.day || dayOf(now()), at, true);
}
function buttons() {
	$('cams').replaceChildren(...S.cams.map(c => {
		const b = document.createElement('button'); b.textContent = c.name; b.setAttribute('aria-pressed', S.cam?.key === c.key);
		// the same moment, seen by the other camera
		b.onclick = () => { const was = S.live, t = S.clip || S.at ? S.at : undefined; choose(c, was ? undefined : t).then(() => { if (was && c.live) goLive(); }); };
		return b;
	}));
}
const step = n => {
	const t = S.live ? now() : S.at;
	// from the newest video there is only live to go to
	if (n > 0 && S.clip && S.clip === S.clips.at(-1) && fresh(t + n)) onward(); else seek(t + n, false);
};
const pick = (list, dir, t) => dir > 0 ? list.find(m => m[0] > t + 1) : list.findLast(m => m[0] < t - 3);
async function jump(dir) {
	const t = S.live ? now() : S.at;
	let m = pick(S.moves, dir, t);
	// not in the days that are here: look in the next ones, up to a week
	const ask = S.ask, limit = dayOf(dir > 0 ? now() : oldest());
	for (let n = 1; !m && n <= 7; n++) {
		const day = shift(S.day, n * dir);
		if (dir > 0 ? day > limit : day < limit) break;
		if (days.has(day)) continue;
		busy(true);
		let d;
		try { d = await fetchDay(S.cam, day); } catch { break; }
		if (ask !== S.ask || (S.live ? now() : S.at) < t - 1 || (S.live ? now() : S.at) > t + 30) return;
		m = pick(marks(d, clipsOf(d)), dir, t);
	}
	busy(false);
	if (m) seek(m[0], false); else { say(T('nomove')); setTimeout(() => { if ($('note').textContent === T('nomove')) say(''); }, 2500); }
}
$('prev').onclick = () => jump(-1); $('next').onclick = () => jump(1);
$('back').onclick = () => step(-10); $('fwd').onclick = () => step(10);
$('play').onclick = () => { if (S.live) { stopLive(); seek(S.at); } setPlay(!S.want); };
$('speed').onclick = () => { S.speed = SPEEDS[(SPEEDS.indexOf(S.speed) + 1) % SPEEDS.length]; front.playbackRate = S.speed; icons(); };
$('quality').onclick = () => { S.quality = { auto: 'high', high: 'low', low: 'auto' }[S.quality]; remember('quality', S.quality); quality(); };
$('sound').onclick = () => { S.muted = !S.muted; front.muted = S.muted; $('l').muted = S.muted || !!talking; icons(); };
$('live').onclick = () => { if (S.live) { stopLive(); if (S.clips.length) seek(S.clips.at(-1).start); } else goLive(); };
$('full').onclick = () => { const s = $('screen'); if (document.fullscreenElement) document.exitFullscreen(); else if (s.requestFullscreen) s.requestFullscreen(); else (S.live ? $('l') : front).webkitEnterFullscreen?.(); };
$('leave').onclick = async () => { await fetch('leave', { method: 'POST' }).catch(() => {}); location.replace('login'); };
$('pday').onclick = () => openDay(shift(S.day, -1), S.at - 86400);
$('nday').onclick = () => { if (S.day < dayOf(now())) openDay(shift(S.day, 1), Math.min(S.at + 86400, now())); };
$('date').onchange = e => { if (e.target.value) openDay(e.target.value); };
addEventListener('keydown', e => {
	if (e.target.matches('input') || e.ctrlKey || e.metaKey || e.altKey) return;
	const k = { ArrowLeft: () => step(e.shiftKey ? -60 : -10), ArrowRight: () => step(e.shiftKey ? 60 : 10), ' ': () => $('play').click() }[e.key];
	if (!k || (e.key === ' ' && e.target.matches('button, a'))) return;
	e.preventDefault(); k();
});

document.documentElement.lang = lang;
for (const b of document.querySelectorAll('[data-t]')) { b.title = T(b.dataset.t); b.setAttribute('aria-label', b.title); }
for (const b of document.querySelectorAll('[data-l]')) b.textContent = T(b.dataset.l);
$('live').textContent = T('live'); line.setAttribute('aria-label', T('line'));
$('zoom').append(...ZOOMS.map(([z, n]) => { const b = document.createElement('button'); b.textContent = n; b.onclick = () => setZoom(z); return b; }));

(async () => {
	icons(); setZoom(+remember('zoom') || S.zoom);
	while (!await refresh()) { say(T('app')); await new Promise(r => setTimeout(r, 3000)); }
	say('');
	S.quality = ['auto', 'high', 'low'].includes(remember('quality')) ? remember('quality') : 'auto'; quality();
	net?.addEventListener?.('change', quality);
	if (!S.cams.length) { say(T(S.why || 'nocams')); return; }
	await choose(S.cams.find(c => c.key === remember('cam')) || S.cams[0]);
	// more often while the newest videos are on the screen
	let asked = Date.now(), asking = false;
	setInterval(async () => {
		if (asking || Date.now() - asked < (!S.live && now() - S.at < 300 ? 10000 : 30000)) return;
		asking = true; await refresh(); asking = false; asked = Date.now();
	}, 2000);
	setInterval(() => { if (S.live && !drag) draw(); }, 1000);
})();
