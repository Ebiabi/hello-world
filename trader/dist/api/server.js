import express from 'express';
import { config } from '../config.js';
export function startApiServer(controller) {
    const app = express();
    app.use(express.json());
    app.get('/status', (_req, res) => {
        res.json({ ok: true, afk: controller.isAfk(), status: controller.getStatus() });
    });
    app.post('/afk/start', (_req, res) => {
        controller.startAfk();
        res.json({ ok: true });
    });
    app.post('/afk/stop', (_req, res) => {
        controller.stopAfk();
        res.json({ ok: true });
    });
    const server = app.listen(config.expressPort, () => {
        // eslint-disable-next-line no-console
        console.log(`API listening on :${config.expressPort}`);
    });
    return server;
}
//# sourceMappingURL=server.js.map