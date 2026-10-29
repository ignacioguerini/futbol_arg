// Bandera del país de un jugador. Se usa una imagen (flagcdn.com) y no el emoji
// de bandera porque Windows no dibuja esos emojis: muestra "AR" en su lugar.

// Nacionalidad tal como está guardada en players.nationality → código ISO 3166-1.
// Si se carga un jugador de un país que no está acá, se muestra solo el nombre.
const CODIGOS: Record<string, string> = {
  Alemania: "de",
  Angola: "ao",
  Argentina: "ar",
  Australia: "au",
  Austria: "at",
  Bélgica: "be",
  Bolivia: "bo",
  Brasil: "br",
  Bulgaria: "bg",
  Camerún: "cm",
  Canadá: "ca",
  Chile: "cl",
  China: "cn",
  Colombia: "co",
  "Corea del Sur": "kr",
  "Costa de Marfil": "ci",
  "Costa Rica": "cr",
  Croacia: "hr",
  Cuba: "cu",
  Dinamarca: "dk",
  Ecuador: "ec",
  Egipto: "eg",
  "El Salvador": "sv",
  Escocia: "gb-sct",
  Eslovaquia: "sk",
  Eslovenia: "si",
  España: "es",
  "Estados Unidos": "us",
  Francia: "fr",
  Ghana: "gh",
  Grecia: "gr",
  Guatemala: "gt",
  Haití: "ht",
  Honduras: "hn",
  Hungría: "hu",
  Inglaterra: "gb-eng",
  Irlanda: "ie",
  Israel: "il",
  Italia: "it",
  Jamaica: "jm",
  Japón: "jp",
  Líbano: "lb",
  Marruecos: "ma",
  México: "mx",
  Nicaragua: "ni",
  Nigeria: "ng",
  Noruega: "no",
  "Países Bajos": "nl",
  Panamá: "pa",
  Paraguay: "py",
  Perú: "pe",
  Polonia: "pl",
  Portugal: "pt",
  "Reino Unido": "gb",
  "República Checa": "cz",
  "República Dominicana": "do",
  Rumania: "ro",
  Rusia: "ru",
  Senegal: "sn",
  Serbia: "rs",
  Siria: "sy",
  Suecia: "se",
  Suiza: "ch",
  Turquía: "tr",
  Ucrania: "ua",
  Uruguay: "uy",
  Venezuela: "ve",
};

export default function Bandera({ pais }: { pais: string }) {
  const codigo = CODIGOS[pais.trim()];
  if (!codigo) return <>{pais}</>;
  return (
    <span className="bandera-pais">
      <img
        className="bandera"
        src={`https://flagcdn.com/${codigo}.svg`}
        alt=""
        width={20}
        height={14}
        loading="lazy"
      />
      {pais}
    </span>
  );
}
