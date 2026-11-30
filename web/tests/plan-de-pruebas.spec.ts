import { test, expect, type Page } from "@playwright/test";

// Casos de prueba automatizados del plan de pruebas (ver el TP).
// Ninguno crea ni modifica datos: los que escriben en la base (registro
// exitoso, reseñas, votos, foto de perfil) se ejecutan aparte, con una base de prueba.

const NO_ENCONTRADO = "No encontramos lo que buscabas.";

async function puntajes(page: Page) {
  const textos = await page.locator(".tarjeta .puntaje").allTextContents();
  return textos.map((t) => t.trim());
}

function nivelEsperado(promedio: number) {
  if (promedio >= 8.5) return "excelente";
  if (promedio >= 7) return "bueno";
  if (promedio >= 5.5) return "regular";
  if (promedio >= 4) return "flojo";
  return "malo";
}

test.describe("CU-01 Ver equipos", () => {
  test("CP-01 la portada muestra los 30 equipos con su cantidad de jugadores", async ({ page }) => {
    await page.goto("/");
    const tarjetas = page.locator(".tarjeta-equipo");
    await expect(tarjetas).toHaveCount(30);
    await expect(tarjetas.filter({ hasText: "Boca Juniors" })).toContainText(/\d+ jugadores/);
  });
});

test.describe("CU-02 Ver plantel de un equipo", () => {
  test("CP-02 al elegir un equipo se ve su plantel agrupado por posición", async ({ page }) => {
    await page.goto("/");
    await page.locator(".tarjeta-equipo", { hasText: "Boca Juniors" }).click();
    await expect(page).toHaveURL(/\/equipo\/Boca%20Juniors/);
    await expect(page.getByRole("heading", { level: 2, name: /Boca Juniors/ })).toBeVisible();
    await expect(page.locator(".titulo-posicion").first()).toContainText("Arqueros");
    expect(await page.locator(".tarjeta").count()).toBeGreaterThan(0);
  });

  test("CP-03 un equipo inexistente muestra la página de no encontrado", async ({ page }) => {
    await page.goto("/equipo/Equipo%20Inexistente");
    await expect(page.getByText(NO_ENCONTRADO)).toBeVisible();
  });
});

test.describe("CU-03 Listar jugadores", () => {
  test("CP-04 el listado muestra 60 jugadores por página y el total", async ({ page }) => {
    await page.goto("/jugadores");
    await expect(page.locator(".tarjeta")).toHaveCount(60);
    await expect(page.locator(".contador")).toContainText(/\d+ jugadores encontrados/);
    await expect(page.getByText(/Página 1 de \d+/)).toBeVisible();
  });

  test("CP-05 la paginación avanza y una página fuera de rango avisa", async ({ page }) => {
    await page.goto("/jugadores");
    await page.getByRole("link", { name: "Siguiente →" }).click();
    await expect(page).toHaveURL(/pagina=2/);
    await expect(page.getByText(/Página 2 de \d+/)).toBeVisible();

    await page.goto("/jugadores?pagina=999");
    await expect(page.getByText("Esa página no existe.")).toBeVisible();
  });
});

test.describe("CU-04 Ordenar jugadores por puntaje", () => {
  test("CP-06 'Mayor puntaje' ordena de mayor a menor y deja sin reseñas al final", async ({ page }) => {
    await page.goto("/jugadores");
    await page.getByRole("link", { name: /Mayor puntaje/ }).click();
    await expect(page).toHaveURL(/orden=mejor/);
    const valores = await puntajes(page);
    const conPuntaje = valores.filter((v) => v !== "–").map(Number);
    expect(conPuntaje.length).toBeGreaterThan(0);
    expect(conPuntaje).toEqual([...conPuntaje].sort((a, b) => b - a));
    // Todos los "–" van después del último jugador con puntaje.
    expect(valores.slice(0, conPuntaje.length).includes("–")).toBe(false);
  });

  test("CP-07 'Menor puntaje' ordena de menor a mayor y la paginación conserva el orden", async ({ page }) => {
    await page.goto("/jugadores?orden=peor");
    const conPuntaje = (await puntajes(page)).filter((v) => v !== "–").map(Number);
    expect(conPuntaje).toEqual([...conPuntaje].sort((a, b) => a - b));
    await expect(page.getByRole("link", { name: "Siguiente →" })).toHaveAttribute(
      "href",
      "/jugadores?orden=peor&pagina=2"
    );
  });

  test("CP-08 el color del puntaje corresponde a su rango", async ({ page }) => {
    await page.goto("/jugadores?orden=mejor");
    const badges = page.locator(".tarjeta .puntaje:not(.puntaje-vacio)");
    const cantidad = await badges.count();
    expect(cantidad).toBeGreaterThan(0);
    for (let i = 0; i < cantidad; i++) {
      const badge = badges.nth(i);
      const valor = Number((await badge.textContent())?.trim());
      await expect(badge).toHaveClass(new RegExp(`puntaje-${nivelEsperado(valor)}`));
    }
  });
});

test.describe("CU-14 Filtrar jugadores", () => {
  test("CP-29 filtrar por grupo de posición y rango de edad", async ({ page }) => {
    await page.goto("/jugadores");
    await page.getByLabel("Posición").selectOption("delanteros");
    await page.getByLabel("Edad desde").fill("20");
    await page.getByLabel("Edad hasta").fill("25");
    await page.getByRole("button", { name: "Filtrar" }).click();
    await expect(page).toHaveURL(/posicion=delanteros/);
    // Mientras el servidor arma la página filtrada se ve "Cargando...".
    await expect(page.locator(".tarjeta").first()).toBeVisible();

    const posiciones = await page.locator(".tarjeta .posicion").allTextContents();
    expect(posiciones.length).toBeGreaterThan(0);
    for (const p of posiciones) {
      expect(["Delantero Centro", "Extremo Derecho", "Extremo Izquierdo"]).toContain(p);
    }
    const edades = (await page.locator(".tarjeta p", { hasText: "años" }).allTextContents()).map((t) =>
      Number(t.match(/(\d+) años/)![1])
    );
    for (const e of edades) expect(e >= 20 && e <= 25).toBe(true);
  });

  test("CP-30 el orden y la paginación conservan los filtros", async ({ page }) => {
    await page.goto("/jugadores?posicion=defensores");
    await page.getByRole("link", { name: /Mayor puntaje/ }).click();
    await expect(page).toHaveURL(/orden=mejor/);
    await expect(page).toHaveURL(/posicion=defensores/);
    await expect(page.getByLabel("Posición")).toHaveValue("defensores");
    await expect(page.getByRole("link", { name: "Siguiente →" })).toHaveAttribute(
      "href",
      "/jugadores?orden=mejor&posicion=defensores&pagina=2"
    );
  });

  test("CP-31 filtros sin resultados lo informan y se pueden quitar", async ({ page }) => {
    await page.goto("/jugadores?posicion=Arquero&edad_min=45");
    await expect(page.getByText("No hay jugadores con esos filtros.")).toBeVisible();
    await page.getByRole("link", { name: "Quitar los filtros" }).click();
    await expect(page).toHaveURL(/\/jugadores$/);
    await expect(page.locator(".tarjeta")).toHaveCount(60);
  });
});

test.describe("CU-05 Buscar jugador", () => {
  test("CP-09 buscar por parte del nombre encuentra al jugador", async ({ page }) => {
    await page.goto("/");
    await page.getByPlaceholder("Buscar jugador por nombre...").fill("Herazo");
    await page.getByRole("button", { name: "Buscar" }).click();
    await expect(page).toHaveURL(/\/buscar\?q=Herazo/);
    await expect(page.locator(".tarjeta", { hasText: "Diego Herazo" })).toBeVisible();
  });

  test("CP-10 una búsqueda de 1 letra no se envía y el servidor también la rechaza", async ({ page }) => {
    await page.goto("/");
    const campo = page.getByPlaceholder("Buscar jugador por nombre...");
    await campo.fill("a");
    await page.getByRole("button", { name: "Buscar" }).click();
    await expect(page).toHaveURL("/");
    expect(await campo.evaluate((el: HTMLInputElement) => el.validity.valid)).toBe(false);

    await page.goto("/buscar?q=a");
    await expect(page.getByText("Escribí al menos 2 letras para buscar.")).toBeVisible();
  });

  test("CP-11 una búsqueda sin coincidencias lo informa", async ({ page }) => {
    await page.goto("/buscar?q=zzzzqx");
    await expect(page.getByText("No se encontraron jugadores con ese nombre.")).toBeVisible();
  });
});

test.describe("CU-06 Ver ficha de jugador", () => {
  test("CP-12 la ficha de un jugador con reseñas muestra su promedio y sus reseñas", async ({ page }) => {
    await page.goto("/jugadores?orden=mejor");
    const primera = page.locator(".tarjeta").first();
    const nombre = (await primera.locator("h2").textContent())!.trim();
    const puntaje = (await primera.locator(".puntaje").textContent())!.trim();
    await primera.click();
    await expect(page).toHaveURL(/\/jugador\/\d+/);
    await expect(page.getByText(nombre).first()).toBeVisible();
    await expect(page.getByText(new RegExp(`Promedio: ${puntaje.replace(".", "\\.")}`))).toBeVisible();
  });

  test("CP-13 un id de jugador inválido o inexistente muestra no encontrado", async ({ page }) => {
    await page.goto("/jugador/abc");
    await expect(page.getByText(NO_ENCONTRADO)).toBeVisible();
    await page.goto("/jugador/99999999");
    await expect(page.getByText(NO_ENCONTRADO)).toBeVisible();
  });

  test("CP-14 un visitante no ve el formulario de reseña sino el pedido de iniciar sesión", async ({ page }) => {
    await page.goto("/jugadores?orden=mejor");
    await page.locator(".tarjeta").first().click();
    await expect(page.getByText("Para dejar una reseña necesitás")).toBeVisible();
    await expect(page.getByLabel("Rating (1.0 a 10.0)")).toHaveCount(0);
  });
});

test.describe("CU-07 Registrarse", () => {
  test("CP-15 un nombre de usuario ya usado se rechaza", async ({ page }) => {
    await page.goto("/registro");
    await page.getByLabel("Usuario").fill("Ignacio");
    await page.getByLabel("Email").fill("cp15-prueba@example.com");
    await page.getByLabel("Contraseña").fill("clave123");
    await page.locator("form .btn-enviar").click();
    await expect(page.getByText("El nombre de usuario ya está en uso.")).toBeVisible();
  });

  test("CP-16 una contraseña de menos de 6 caracteres no se envía", async ({ page }) => {
    await page.goto("/registro");
    await page.getByLabel("Usuario").fill("usuario_cp16");
    await page.getByLabel("Email").fill("cp16-prueba@example.com");
    const clave = page.getByLabel("Contraseña");
    await clave.fill("12345");
    await page.locator("form .btn-enviar").click();
    await expect(page).toHaveURL(/\/registro/);
    expect(await clave.evaluate((el: HTMLInputElement) => el.validity.tooShort)).toBe(true);
  });
});

test.describe("CU-08 Iniciar sesión", () => {
  test("CP-18 credenciales incorrectas muestran un error", async ({ page }) => {
    await page.goto("/login");
    await page.getByLabel("Email").fill("no-existe-cp18@example.com");
    await page.getByLabel("Contraseña").fill("incorrecta");
    await page.getByRole("button", { name: "Entrar" }).click();
    await expect(page.getByText("Email o contraseña incorrectos.")).toBeVisible();
    await expect(page).toHaveURL(/\/login/);
  });
});

test.describe("CU-12 Ver perfil de usuario", () => {
  test("CP-25 el perfil público muestra las reseñas y la confiabilidad", async ({ page }) => {
    await page.goto("/perfil/Ignacio");
    await expect(page.getByRole("heading", { name: "Ignacio" })).toBeVisible();
    await expect(page.getByText("confiabilidad")).toBeVisible();
    await expect(page.getByText(/reseñas?$/).first()).toBeVisible();
  });

  test("CP-26 un perfil inexistente muestra no encontrado", async ({ page }) => {
    await page.goto("/perfil/usuario-que-no-existe-cp26");
    await expect(page.getByText(NO_ENCONTRADO)).toBeVisible();
  });
});
