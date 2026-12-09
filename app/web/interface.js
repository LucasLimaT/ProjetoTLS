/*
 * Liga os formulários HTML às rotas do cofre por requisições de mesma origem.
 * A senha só entra no corpo do POST. O navegador gerencia o cookie HttpOnly.
 * O identificador devolvido pelo upload vira um link de download autorizado.
 */

const formulariosConta = [document.querySelector("#cadastro"), document.querySelector("#login")];
const mensagensDeSucesso = {
  cadastro: "Conta cadastrada. Você já pode entrar.",
  login: "Sessão iniciada.",
};

for (const formulario of formulariosConta) {
  formulario.addEventListener("submit", async (evento) => {
    evento.preventDefault();                                       // Mantém a página durante o POST.
    const estado = document.querySelector("#estado-" + formulario.id);
    const campos = new FormData(formulario);
    estado.textContent = "Enviando…";

    try {
      const resposta = await fetch(formulario.action, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(Object.fromEntries(campos)),
      });
      estado.textContent = resposta.ok
        ? mensagensDeSucesso[formulario.id]
        : (await resposta.json()).detail;
    } catch {
      estado.textContent = "Falha ao concluir. Confira a conexão e tente novamente.";
    } finally {
      formulario.elements.senha.value = "";                        // Limpa a senha após o envio.
    }
  });
}

const upload = document.querySelector("#arquivos");
upload.addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const estado = document.querySelector("#estado-arquivos");
  const arquivo = upload.elements.arquivo.files[0];
  estado.textContent = "Enviando…";

  try {
    const resposta = await fetch(upload.action, {
      method: "POST",
      headers: { "Content-Type": "application/octet-stream" },
      body: arquivo,
    });
    if (!resposta.ok) {
      estado.textContent = resposta.status === 413
        ? "Selecione um arquivo de até 1 MiB."
        : (await resposta.json()).detail;
      return;
    }

    const { id } = await resposta.json();
    const item = document.createElement("li");
    const link = document.createElement("a");
    link.href = "/arquivos/" + encodeURIComponent(id);
    link.textContent = "Baixar " + arquivo.name;                    // O nome local entra como texto.
    item.append(link);
    document.querySelector("#downloads").append(item);
    estado.textContent = "Arquivo cifrado e armazenado.";
    upload.reset();
  } catch {
    estado.textContent = "Falha ao enviar. Confira a conexão e tente novamente.";
  }
});
