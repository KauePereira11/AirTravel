const campoIda = document.getElementById("data-ida");
const campoVolta = document.getElementById("data-volta");
const campoDestino = document.getElementById("destino");
const tiposDeViagem = document.querySelectorAll('input[name="tipo-viagem"]');

function dataDeHoje() {
  const hoje = new Date();
  const mes = String(hoje.getMonth() + 1).padStart(2, "0");
  const dia = String(hoje.getDate()).padStart(2, "0");

  return `${hoje.getFullYear()}-${mes}-${dia}`;
}

function viagemComVolta() {
  const escolhido = document.querySelector('input[name="tipo-viagem"]:checked');

  return escolhido !== null && escolhido.value === "ida-volta";
}

function atualizarCampoVolta() {
  const comVolta = viagemComVolta();

  campoVolta.disabled = !comVolta;
  campoVolta.required = comVolta;

  if (!comVolta) {
    campoVolta.value = "";
  }
}

function atualizarDatasMinimas() {
  if (campoVolta.value && campoIda.value && campoVolta.value < campoIda.value) {
    campoVolta.value = "";
  }
}

const destinoDaUrl = new URLSearchParams(window.location.search).get("destino");

if (destinoDaUrl && campoDestino) {
  campoDestino.value = destinoDaUrl;
}

tiposDeViagem.forEach(function (opcao) {
  opcao.addEventListener("change", atualizarCampoVolta);
});

campoIda.addEventListener("change", atualizarDatasMinimas);

atualizarDatasMinimas();
atualizarCampoVolta();
