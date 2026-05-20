import React, { useMemo, useState } from "react";

const LANGS: Array<{ group: string; label: string; native: string; code: string }> = [
  { group: "Indo-Aryan", label: "English", native: "English", code: "eng_Latn" },
  { group: "Indo-Aryan", label: "Hindi", native: "हिन्दी", code: "hin_Deva" },
  { group: "Dravidian", label: "Kannada", native: "ಕನ್ನಡ", code: "kan_Knda" },
  { group: "Dravidian", label: "Tamil", native: "தமிழ்", code: "tam_Taml" },
  { group: "Dravidian", label: "Telugu", native: "తెలుగు", code: "tel_Telu" },
  { group: "Indo-Aryan", label: "Marathi", native: "मराठी", code: "mar_Deva" },
  { group: "Indo-Aryan", label: "Bengali", native: "বাংলা", code: "ben_Beng" },
  { group: "Indo-Aryan", label: "Gujarati", native: "ગુજરાતી", code: "guj_Gujr" },
  { group: "Dravidian", label: "Malayalam", native: "മലയാളം", code: "mal_Mlym" },
  { group: "Indo-Aryan", label: "Punjabi", native: "ਪੰਜਾਬੀ", code: "pan_Guru" },
  { group: "Indo-Aryan", label: "Odia", native: "ଓଡ଼ିଆ", code: "ory_Orya" },
  { group: "Indo-Aryan", label: "Assamese", native: "অসমীয়া", code: "asm_Beng" },
  { group: "Others", label: "Urdu", native: "اردو", code: "urd_Arab" },
  { group: "Indo-Aryan", label: "Konkani", native: "कोंकणी", code: "kok_Deva" },
  { group: "Others", label: "Manipuri", native: "ꯃꯤꯇꯩꯂꯣꯟ", code: "mni_Mtei" },
  { group: "Indo-Aryan", label: "Nepali", native: "नेपाली", code: "npi_Deva" },
  { group: "Indo-Aryan", label: "Sanskrit", native: "संस्कृतम्", code: "san_Deva" },
  { group: "Others", label: "Sindhi", native: "سنڌي", code: "snd_Arab" },
  { group: "Others", label: "Kashmiri", native: "کٲشُر", code: "kas_Arab" },
  { group: "Indo-Aryan", label: "Dogri", native: "डोगरी", code: "doi_Deva" },
  { group: "Others", label: "Bodo", native: "बड़ो", code: "brx_Deva" },
  { group: "Others", label: "Santhali", native: "ᱥᱟᱱᱛᱟᱲᱤ", code: "sat_Olck" }
];

export default function LanguageSelector(props: { value: string; onChange: (code: string) => void }) {
  const [q, setQ] = useState("");
  const options = useMemo(() => {
    const qq = q.trim().toLowerCase();
    if (!qq) return LANGS;
    return LANGS.filter((l) => (l.label + " " + l.native + " " + l.code).toLowerCase().includes(qq));
  }, [q]);

  const grouped = useMemo(() => {
    const m = new Map<string, typeof options>();
    for (const o of options) {
      m.set(o.group, [...(m.get(o.group) ?? []), o]);
    }
    return Array.from(m.entries());
  }, [options]);

  return (
    <div className="w-full">
      <label className="block text-sm font-medium text-slate-700">Output language</label>
      <input
        value={q}
        onChange={(e) => setQ(e.target.value)}
        placeholder="Search languages…"
        className="mt-1 w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm shadow-sm focus:border-blue-500 focus:outline-none"
      />
      <select
        value={props.value}
        onChange={(e) => props.onChange(e.target.value)}
        className="mt-2 w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm shadow-sm focus:border-blue-500 focus:outline-none"
      >
        {grouped.map(([group, items]) => (
          <optgroup key={group} label={group}>
            {items.map((l) => (
              <option key={l.code} value={l.code}>
                {l.label} — {l.native}
              </option>
            ))}
          </optgroup>
        ))}
      </select>
    </div>
  );
}

