const API_URL = "http://127.0.0.1:8000";

// Carga todos los jugadores al abrir la página
window.onload = function () {
    cargarJugadores();
};

// Trae todos los jugadores de la API
async function cargarJugadores() {
    limpiarError();
    mostrarCargando();

    try {
        const respuesta = await fetch(`${API_URL}/players/?limit=100`);
        const jugadores = await respuesta.json();
        mostrarJugadores(jugadores);
    } catch (error) {
        mostrarError("No se pudo conectar con la API. ¿Está corriendo el servidor?");
    }
}

// Busca jugadores por nombre
async function buscarJugador() {
    const nombre = document.getElementById("inputBuscar").value.trim();

    if (nombre.length < 2) {
        mostrarError("Escribí al menos 2 letras para buscar.");
        return;
    }

    limpiarError();
    mostrarCargando();

    try {
        const respuesta = await fetch(`${API_URL}/players/buscar?nombre=${encodeURIComponent(nombre)}`);

        if (respuesta.status === 404) {
            mostrarError(`No se encontraron jugadores con el nombre "${nombre}".`);
            document.getElementById("lista-jugadores").innerHTML = "";
            document.getElementById("contador").textContent = "";
            return;
        }

        const jugadores = await respuesta.json();
        mostrarJugadores(jugadores);
    } catch (error) {
        mostrarError("No se pudo conectar con la API. ¿Está corriendo el servidor?");
    }
}

// Dibuja las tarjetas en pantalla
function mostrarJugadores(jugadores) {
    const contenedor = document.getElementById("lista-jugadores");
    const contador = document.getElementById("contador");

    if (jugadores.length === 0) {
        contenedor.innerHTML = "<p>No hay jugadores cargados.</p>";
        contador.textContent = "";
        return;
    }

    contador.textContent = `${jugadores.length} jugador${jugadores.length !== 1 ? "es" : ""} encontrado${jugadores.length !== 1 ? "s" : ""}`;

    contenedor.innerHTML = jugadores.map(jugador => `
        <div class="tarjeta">
            <h2>${jugador.name}</h2>
            <span class="posicion">${jugador.position}</span>
            <p class="club">🏟️ ${jugador.club}</p>
            <p>🌍 ${jugador.nationality}</p>
            <p>🎂 ${jugador.age} años</p>
            ${jugador.bio ? `<p>📝 ${jugador.bio}</p>` : ""}
        </div>
    `).join("");
}

// Muestra un mensaje de cargando
function mostrarCargando() {
    document.getElementById("lista-jugadores").innerHTML = "<p style='text-align:center; color:#888;'>Cargando jugadores...</p>";
    document.getElementById("contador").textContent = "";
}

// Muestra un mensaje de error
function mostrarError(mensaje) {
    const div = document.getElementById("mensaje-error");
    div.textContent = mensaje;
    div.classList.remove("oculto");
}

// Limpia el mensaje de error
function limpiarError() {
    const div = document.getElementById("mensaje-error");
    div.textContent = "";
    div.classList.add("oculto");
}

// Buscar al presionar Enter
document.addEventListener("DOMContentLoaded", function () {
    document.getElementById("inputBuscar").addEventListener("keydown", function (e) {
        if (e.key === "Enter") buscarJugador();
    });
});