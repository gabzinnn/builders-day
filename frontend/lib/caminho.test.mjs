import assert from "node:assert/strict";
import { test } from "node:test";
import { areaDoCaminho, caminhoSeguro, ehTelaDeLogin, urlDoLogin } from "./caminho.ts";

test("aceita só caminhos internos", () => {
  assert.equal(caminhoSeguro("/operador"), "/operador");
  assert.equal(caminhoSeguro("/prefeitura/?aba=ocorrencias&linha=371"), "/prefeitura/?aba=ocorrencias&linha=371");
  for (const ruim of ["https://evil.com", "//evil.com", "/\\evil.com", "\\\\evil.com", "javascript:alert(1)", "evil.com", "/a\nb", "", null, undefined, "/" + "a".repeat(400)]) {
    assert.equal(caminhoSeguro(ruim), null, String(ruim));
  }
});

test("telas de login não viram destino (sem laço)", () => {
  assert.equal(caminhoSeguro("/operador/login"), null);
  assert.equal(caminhoSeguro("/conta/entrar/?x=1"), null);
  assert.equal(ehTelaDeLogin("/prefeitura/login/"), true);
});

test("área protegida pelo caminho", () => {
  assert.equal(areaDoCaminho("/operador/")?.login, "/operador/login/");
  assert.equal(areaDoCaminho("/prefeitura")?.login, "/prefeitura/login/");
  assert.equal(areaDoCaminho("/conta/")?.login, "/conta/entrar/");
  assert.equal(areaDoCaminho("/operador/login/"), null);
  assert.equal(areaDoCaminho("/"), null);
  assert.equal(areaDoCaminho("/contato"), null);
});

test("url do login leva o aviso e a volta", () => {
  const area = areaDoCaminho("/prefeitura/");
  assert.equal(urlDoLogin(area, "/prefeitura/?aba=chat"), "/prefeitura/login/?expirou=1&volta=%2Fprefeitura%2F%3Faba%3Dchat");
  assert.equal(urlDoLogin(area, "https://evil.com"), "/prefeitura/login/?expirou=1");
});
