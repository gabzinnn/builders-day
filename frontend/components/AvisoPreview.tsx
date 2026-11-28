import { PREVIEW } from "@/lib/preview";

export function AvisoPreview() {
  if (!PREVIEW) return null;
  return (
    <p role="status" className="bg-atencao-fundo px-4 py-2 text-center text-sm font-medium text-atencao">
      Pré-visualização local: dados de exemplo, não são ao vivo.
    </p>
  );
}
