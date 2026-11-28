import axios from "axios";

// Único serviço externo do frontend: transforma o endereço digitado em coordenadas (Nominatim, do OpenStreetMap).
// O texto digitado é enviado para eles; o aviso fica no rodapé ("Seus dados"). Nada é guardado por nós.
// Só é chamado quando a pessoa envia o formulário (a política do serviço pede no máximo 1 consulta por segundo, sem autocompletar).
const nominatim = axios.create({ baseURL: "https://nominatim.openstreetmap.org", timeout: 10_000 });

// raioArea: quando o resultado é uma área grande (ilha, bairro, campus), metade da diagonal dela em metros.
export type Lugar = { nome: string; lat: number; lng: number; raioArea?: number };

export async function buscarEndereco(texto: string): Promise<Lugar[]> {
  const { data } = await nominatim.get<{ display_name: string; lat: string; lon: string; boundingbox?: string[] }[]>("/search", {
    params: {
      q: texto, format: "jsonv2", limit: 4, countrycodes: "br", "accept-language": "pt-BR",
      viewbox: "-43.8,-22.7,-43.0,-23.1", bounded: 1, // só dentro do município do Rio
    },
  });
  return data.map((d) => {
    const [s, n, w, e] = (d.boundingbox ?? []).map(Number);
    const raio = d.boundingbox ? Math.hypot((n - s) * 110_540, (e - w) * 105_000) / 2 : 0;
    return { nome: d.display_name.split(",").slice(0, 3).join(","), lat: Number(d.lat), lng: Number(d.lon), ...(raio > 700 ? { raioArea: raio } : {}) };
  });
}

// Endereço aproximado de uma posição (Nominatim reverse), para a pessoa conferir onde o aparelho a achou.
// Só roda quando ela toca em "Usar minha localização"; a posição vai ao OpenStreetMap e nada é guardado por nós.
export async function enderecoDe(lat: number, lng: number): Promise<string | undefined> {
  const { data } = await nominatim.get<{ address?: Record<string, string>; display_name?: string }>("/reverse", {
    params: { lat, lon: lng, format: "jsonv2", zoom: 18, "accept-language": "pt-BR" },
  });
  const a = data.address ?? {};
  const rua = [a.road ?? a.pedestrian ?? a.footway, a.house_number].filter(Boolean).join(", ");
  const bairro = a.suburb ?? a.neighbourhood ?? a.city_district;
  return [rua, bairro].filter(Boolean).join(" · ") || data.display_name?.split(",").slice(0, 2).join(",");
}
