// Verificadores dos formulários. O banco confere de novo (backend/migrations/003 e as validações das rotas):
// aqui é para a pessoa ver o erro na hora, campo por campo, em português.

export const soDigitos = (v: string) => v.replace(/\D/g, "");

// CPF com os dois dígitos verificadores (o mesmo cálculo da função cpf_valido no banco).
export function cpfValido(cpf: string): boolean {
  const d = soDigitos(cpf);
  if (d.length !== 11 || /^(\d)\1{10}$/.test(d)) return false;
  const digito = (ate: number) => {
    let soma = 0;
    for (let i = 0; i < ate; i++) soma += Number(d[i]) * (ate + 1 - i);
    const resto = (soma * 10) % 11;
    return resto === 10 ? 0 : resto;
  };
  return digito(9) === Number(d[9]) && digito(10) === Number(d[10]);
}

// 000.000.000-00 enquanto a pessoa digita.
export function formatarCpf(v: string): string {
  const d = soDigitos(v).slice(0, 11);
  return d.replace(/^(\d{3})(\d)/, "$1.$2").replace(/^(\d{3})\.(\d{3})(\d)/, "$1.$2.$3").replace(/\.(\d{3})(\d{1,2})$/, ".$1-$2");
}

// Só os dígitos do meio aparecem na tela: ***.982.247-**
export const cpfMascarado = (cpf: string) => {
  const d = soDigitos(cpf);
  return d.length === 11 ? `***.${d.slice(3, 6)}.${d.slice(6, 9)}-**` : "";
};

export const limparNome = (v: string) => v.replace(/\s+/g, " ").trim();

export function erroNome(v: string): string | undefined {
  const nome = limparNome(v);
  if (!nome) return "Escreva o seu nome.";
  if (!/^[\p{L}' .-]+$/u.test(nome)) return "Use só letras no nome.";
  if (nome.length < 5 || !nome.includes(" ")) return "Escreva nome e sobrenome.";
  if (nome.length > 80) return "O nome pode ter até 80 letras.";
}

export function erroCpf(v: string): string | undefined {
  if (!soDigitos(v)) return "Escreva o seu CPF.";
  if (soDigitos(v).length !== 11) return "O CPF tem 11 números.";
  if (!cpfValido(v)) return "Esse CPF não é válido. Confira os números.";
}

export function erroEmail(v: string): string | undefined {
  const email = v.trim();
  if (!email) return "Escreva o seu e-mail.";
  if (email.length > 254 || !/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email)) return "Esse e-mail não parece certo. Exemplo: voce@exemplo.com";
}

export function erroSenha(v: string, nova: boolean): string | undefined {
  if (!v) return "Escreva a sua senha.";
  if (!nova) return;
  if (v.length < 8) return "Use pelo menos 8 caracteres.";
  if (!/[A-Za-z]/.test(v) || !/\d/.test(v)) return "Misture letras e números.";
}
