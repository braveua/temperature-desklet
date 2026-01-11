/* desklet.js – асинхронный вариант */
const Desklet   = imports.ui.desklet;
const St        = imports.gi.St;
const Gio       = imports.gi.Gio;
const GLib      = imports.gi.GLib;
const Mainloop  = imports.mainloop;

class OracleTempDesklet extends Desklet.Desklet {
    constructor(metadata) {
        super(metadata);

        this.label = new St.Label({ style_class: 'oracle-temp-label',
                                    text: "⏳ Загрузка…" });
        this.setContent(this.label);

        // Путь к скрипту (абсолютный)
        this.scriptPath = GLib.get_home_dir() +
            "/.local/share/cinnamon/desklets/oracle-temperature@brave/oracle_temp.py";

        this.refreshInterval = 30;   // сек.
        this._update();              // первый запуск
    }

    /** Асинхронный запуск python‑скрипта */
    _runScriptAsync(callback) {
        try {
            // Создаём Subprocess, указывая, что нам нужны stdout и stderr
            let proc = new Gio.Subprocess({
                argv: [this.scriptPath],
                flags: Gio.SubprocessFlags.STDOUT_PIPE |
                       Gio.SubprocessFlags.STDERR_PIPE
            });

            // Запускаем процесс
            proc.init(null);

            // Читаем stdout/stderr полностью, когда процесс завершится
            proc.communicate_utf8_async(null, null, (proc, res) => {
                try {
                    let [ok, out, err] = proc.communicate_utf8_finish(res);
                    // `out` и `err` – строки UTF‑8 (может быть пусто)
                    callback(ok, out.trim(), err.trim());
                } catch (e) {
                    // Ошибка при чтении (например, процесс не удалось запустить)
                    global.logError("[OracleDesklet] Subprocess error: " + e);
                    callback(false, "", e.message);
                }
            });
        } catch (e) {
            // Ошибка создания Subprocess (не найден файл, нет прав и т.п.)
            global.logError("[OracleDesklet] Cannot start subprocess: " + e);
            callback(false, "", e.message);
        }
    }

    /** Обновление UI */
    _update() {
        // !!! ВАЖНО: Очистить предыдущий таймер перед запуском нового обновления
        if (this._timer) Mainloop.source_remove(this._timer);

        this._runScriptAsync((ok, stdout, stderr) => {
            if (!ok) {
                // Процесс не стартовал или завершился с ошибкой
                this.label.set_text(`❗ Error`);
                global.log("[OracleDesklet] subprocess failed, stderr: " + stderr);
                return;
            }

            // Если скрипт вернул слово "Error", тоже показываем ошибку
            if (stdout === "Error" || stdout === "") {
                this.label.set_text(`❗ Error`);
                if (stderr) {
                    global.log("[OracleDesklet] script stderr: " + stderr);
                }
            } else {
                // Всё прошло успешно – выводим температуру
                this.label.set_text(`🌡️ ${stdout} °C`);
            }
        });

        // Планируем следующее обновление
        this._timer = Mainloop.timeout_add_seconds(this.refreshInterval,
            () => {
                this._update();
                return true;   // продолжаем цикл
            });
    }

    on_desklet_removed() {
        if (this._timer) {
            Mainloop.source_remove(this._timer);
            this._timer = null;
        }
    }
}

/* entry point */
function main(metadata) {
    return new OracleTempDesklet(metadata);
}