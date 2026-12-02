// Encrypts build/notes.json with the presenter passphrase (AES-GCM, key from PBKDF2-SHA256, 200k rounds).
// Prints {enc:{salt,iv,ct}, hash} as JSON. The passphrase itself is never written into the page.
import fs from 'node:fs';
const [,, notesPath, passPath] = process.argv;
const pass = fs.readFileSync(passPath, 'utf8').replace(/\r?\n$/, '');
const data = new TextEncoder().encode(fs.readFileSync(notesPath, 'utf8'));
const { subtle } = globalThis.crypto;
const salt = crypto.getRandomValues(new Uint8Array(16)), iv = crypto.getRandomValues(new Uint8Array(12));
const km = await subtle.importKey('raw', new TextEncoder().encode(pass), 'PBKDF2', false, ['deriveKey']);
const key = await subtle.deriveKey({ name: 'PBKDF2', salt, iterations: 200000, hash: 'SHA-256' }, km, { name: 'AES-GCM', length: 256 }, false, ['encrypt']);
const ct = new Uint8Array(await subtle.encrypt({ name: 'AES-GCM', iv }, key, data));
const hash = Buffer.from(await subtle.digest('SHA-256', new TextEncoder().encode(pass))).toString('hex');
const b = u => Buffer.from(u).toString('base64');
process.stdout.write(JSON.stringify({ enc: { salt: b(salt), iv: b(iv), ct: b(ct) }, hash }));
