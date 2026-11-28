import axios from "axios";

// Único serviço externo do frontend: transforma o endereço digitado em coordenadas (Nominatim, do OpenStreetMap).
// O texto digitado é enviado para eles, então a tela avisa a pessoa; nada é guardado por nós.
// Só é chamado quando a pessoa envia o formulário (a política do serviço pede no máximo 1 consulta por segundo, sem autocompletar).
const nominatim = axios.create({ baseURL: "https://nominatim.openstreetmap.org", timeout: 10_000 });

export type Lugar = { nome: string; lat: number; lng: number };

export async function buscarEndereco(texto: string): Promise<Lugar[]> {
  const { data } = await nominatim.get<{ display_name: string; lat: string; lon: string }[]>("/search", {
    params: {
      q: texto, format: "jsonv2", limit: 4, countrycodes: "br", "accept-language": "pt-BR",
      viewbox: "-43.8,-22.7,-43.0,-23.1", bounded: 1, // só dentro do município do Rio
    },
  });
  return data.map((d) => ({ nome: d.display_name.split(",").slice(0, 3).join(","), lat: Number(d.lat), lng: Number(d.lon) }));
}
