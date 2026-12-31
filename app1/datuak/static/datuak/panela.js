// Kontrol-panela: karga osoaren berrespena eta botoiak blokeatu eskaera amaitu arte
const berretsi = document.getElementById("berretsi");
document.getElementById("karga-osoa").addEventListener("click", () => berretsi.showModal());
document.getElementById("utzi").addEventListener("click", () => berretsi.close());

for (const formularioa of document.querySelectorAll("form[data-itxaron]")) {
  formularioa.addEventListener("submit", () => {
    formularioa.querySelector("button.nagusia").textContent = formularioa.dataset.itxaron;
    for (const botoia of document.querySelectorAll("main button, dialog button")) {
      botoia.disabled = true;
    }
  });
}
