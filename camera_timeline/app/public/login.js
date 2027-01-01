// Made by AI (Claude)
'use strict';
const WORDS = {
	en: { name: 'Name', password: 'Password', enter: 'Sign in', wrong: 'Wrong name or password.', nobody: 'Nobody can sign in yet. Add yourself to the users in config.yaml, with a password of at least 8 characters.', wait: 'Too many attempts. Try again in {s} seconds.', app: 'The app is not responding.' },
	pt: { name: 'Nome', password: 'Palavra-passe', enter: 'Entrar', wrong: 'Nome ou palavra-passe errados.', nobody: 'Ainda ninguém pode entrar. Junta-te aos utilizadores no config.yaml, com uma palavra-passe de pelo menos 8 caracteres.', wait: 'Demasiadas tentativas. Tenta outra vez daqui a {s} segundos.', app: 'A app não responde.' },
};
const lang = (navigator.languages || [navigator.language]).some(l => /^pt/i.test(l)) ? 'pt' : 'en';
document.documentElement.lang = lang;
for (const e of document.querySelectorAll('[data-l]')) e.textContent = WORDS[lang][e.dataset.l];
const form = document.getElementById('login'), wrong = document.getElementById('wrong');
form.onsubmit = async e => {
	e.preventDefault();
	const button = form.querySelector('button');
	button.disabled = true; wrong.textContent = '';
	try {
		const r = await fetch('login', { method: 'POST', body: new URLSearchParams(new FormData(form)) });
		if (r.ok) { location.replace('./'); return; }
		const said = await r.json();
		wrong.textContent = (WORDS[lang][said.error] || WORDS[lang].app).replace('{s}', said.seconds);
	} catch { wrong.textContent = WORDS[lang].app; }
	button.disabled = false;
	form.elements.password.select();
};
