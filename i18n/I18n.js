// The installer's languages: English (the text in the QML itself) and four translations,
// each a catalog keyed by the English text. A string missing from a catalog shows in
// English, so a new string never shows blank. %1, %2, ... stand for what is put in.
.pragma library
.import "ro.js" as Ro
.import "nl.js" as Nl
.import "fr.js" as Fr
.import "es.js" as Es

var languages = [
    { code: "en", name: "English" },
    { code: "ro", name: "Română" },
    { code: "nl", name: "Nederlands" },
    { code: "fr", name: "Français" },
    { code: "es", name: "Español" }
];

// the system locale each language installs (install.toml [system] locale)
var locales = { en: "en_US.UTF-8", ro: "ro_RO.UTF-8", nl: "nl_NL.UTF-8", fr: "fr_FR.UTF-8", es: "es_ES.UTF-8" };

var catalogs = { ro: Ro.strings, nl: Nl.strings, fr: Fr.strings, es: Es.strings };

// "ro_RO.UTF-8", "fr_BE.UTF-8", "nl" -> its language, English for anything else
function fromLocale(loc) {
    var code = String(loc || "").toLowerCase().split(/[_.@-]/)[0];
    return locales[code] ? code : "en";
}

// the text in each of the five languages: to size a box once for all of them
function every(text) { return languages.map(function (l) { return tr(l.code, text); }); }

function localeFor(code) { return locales[code] || locales.en; }

function tr(lang, text, args) {
    var cat = catalogs[lang];
    var s = (cat && cat[text]) || text;
    if (args)
        for (var i = 0; i < args.length; i++)
            s = s.split("%" + (i + 1)).join(String(args[i]));
    return s;
}
