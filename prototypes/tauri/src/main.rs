fn main() {
    tauri::Builder::default()
        .run(tauri::generate_context!())
        .expect("Falha ao iniciar a janela de ensaio");
}
