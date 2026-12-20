
document.addEventListener("DOMContentLoaded", () => {
    const menuItems = document.querySelectorAll(".menu-item");

    function atualizarMenu() {
        const caminhoAtual = window.location.pathname.replace(/\/$/, "") || "/";
        const hashAtual = window.location.hash;

        let opcaoAtiva = null;

        menuItems.forEach((item) => {
            item.classList.remove("active");

            // Considera a URL da página atual como referência.
            const destino = new URL(
                item.getAttribute("href"),
                window.location.href
            );

            const caminhoDestino =
                destino.pathname.replace(/\/$/, "") || "/";

            if (caminhoDestino !== caminhoAtual) {
                return;
            }

            if (destino.hash) {
                if (destino.hash === hashAtual) {
                    opcaoAtiva = item;
                }
            } else if (!hashAtual) {
                opcaoAtiva = item;
            }
        });

        if (opcaoAtiva) {
            opcaoAtiva.classList.add("active");
        }
    }

    atualizarMenu();

    window.addEventListener("hashchange", atualizarMenu);
});
