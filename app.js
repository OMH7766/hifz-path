/*
  app.js: the behaviour of the page.

  Almost every app (including the full Hifz Path prototype) follows this loop:

      STATE  --render-->  SCREEN  --user clicks-->  EVENT  --changes-->  STATE  --> ...

  - STATE  = the variables that describe "where we are" (which ayah, the loaded data).
  - RENDER = a function that makes the screen match the state.
  - EVENTS = code that runs when the user does something; it changes the state,
             then asks for a render.
  Read this file top to bottom: it is laid out in that order.
*/

// ---------- 1. STATE ----------
// "const" can never be reassigned. "let" can. Use const unless you need to change it.
const SURAH_NUMBER = 112;   // Al-Ikhlas. Try changing this to 1 or 114!

let surah = null;           // the surah object, once it is loaded (null = "nothing yet")
let currentIndex = 0;       // which ayah we show. Arrays count from 0, so 0 = ayah 1.


// ---------- 2. FIND THE HTML ELEMENTS WE WILL CHANGE ----------
// document.getElementById looks up the element with that id="" in index.html.
const nameElement = document.getElementById('surah-name');
const counterElement = document.getElementById('ayah-counter');
const arabicElement = document.getElementById('ayah-arabic');
const transliterationElement = document.getElementById('ayah-transliteration');
const translationElement = document.getElementById('ayah-translation');
const prevButton = document.getElementById('prev-button');
const nextButton = document.getElementById('next-button');


// ---------- 3. LOADING DATA ----------
// The Quran text lives in data/surahs/<number>.json. Open data/surahs/112.json
// in your editor to see its shape: an object with a "verses" array inside.
//
// Loading a file takes time, so fetch() returns a Promise ("I'll give you the
// answer later"). "async" + "await" let us write code that waits for it
// without freezing the page.
async function loadSurah(number) {
  const response = await fetch(`data/surahs/${number}.json`);  // `...${x}...` inserts x into the text
  if (!response.ok) {
    throw new Error(`Could not load surah ${number} (HTTP ${response.status})`);
  }
  return await response.json();   // turn the JSON text into a JavaScript object
}


// ---------- 4. RENDER: make the screen match the state ----------
function render() {
  const verse = surah.verses[currentIndex];   // one object: { number, arabic, transliteration, translation }

  nameElement.textContent = `${surah.nameEnglish} · ${surah.nameArabic}`;
  counterElement.textContent = `Ayah ${verse.number} of ${surah.verses.length}`;
  arabicElement.textContent = verse.arabic;
  transliterationElement.textContent = verse.transliteration;
  translationElement.textContent = verse.translation;

  // A comparison like (currentIndex === 0) is true or false: exactly what .disabled needs.
  prevButton.disabled = currentIndex === 0;
  nextButton.disabled = currentIndex === surah.verses.length - 1;
}
// Why textContent and not innerHTML? textContent always shows text as plain
// text. innerHTML would treat it as HTML code, which is a security risk if the
// text ever comes from a user or the internet.


// ---------- 5. EVENTS: what happens when the user clicks ----------
// addEventListener(eventName, function) = "when this happens, run this function".
// () => { ... } is an "arrow function": a short way to write a function.
nextButton.addEventListener('click', () => {
  currentIndex = currentIndex + 1;   // change the state...
  render();                          // ...then redraw. Never edit the screen directly here.
});

prevButton.addEventListener('click', () => {
  currentIndex = currentIndex - 1;
  render();
});


// ---------- 6. START THE APP ----------
async function start() {
  try {
    surah = await loadSurah(SURAH_NUMBER);
    render();
  } catch (error) {
    // try/catch: if anything inside "try" fails, we land here instead of crashing.
    console.error(error);   // shows the details in the browser's developer console (F12)
    nameElement.textContent = 'Could not load the surah.';
    counterElement.textContent = 'Are you running a local server? See LEARNING.md, step "Run it".';
  }
}

start();
