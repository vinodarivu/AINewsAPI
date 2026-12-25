/** Use separate storage for each key and filter. Compatible with Node 24 and modern browsers. */
type Save = (value: string) => void;
export class Pulsewire {
  key: string;
  base: string;
  cursor: string;
  save: Save;
  headers = new Headers();
  seen = new Set<string>();
  constructor(
    key: string,
    base = "http://127.0.0.1:8787",
    cursor = "",
    save: Save = () => {},
  ) {
    this.key = key;
    this.base = base + "/v2/";
    this.save = save;
    this.cursor = cursor;
  }
  async request(
    path: string,
    body?: unknown,
    requestId: string = crypto.randomUUID(),
  ) {
    for (let i = 0; i < 3; i++) {
      const r = await fetch(this.base + path, {
        method: body === undefined ? "GET" : "POST",
        body: JSON.stringify(body),
        headers: {
          Authorization: "Bearer " + this.key,
          "Content-Type": "application/json",
          "Idempotency-Key": requestId,
        },
        signal: AbortSignal.timeout(20000),
      }).catch((e) => {
        if (i === 2 || body !== undefined) throw e;
        return null;
      });
      if (r) {
        this.headers = r.headers;
        if (r.ok) return await r.json();
        if (r.status < 500 || i === 2 || body !== undefined)
          throw Error(
            "HTTP " +
              r.status +
              " · " +
              ((await r.json()).error || "check input"),
          );
      }
      await new Promise((done) => setTimeout(done, 200 * 2 ** i));
    }
    throw Error("Request interrupted");
  }
  checkpoint(cur: string) {
    this.save(cur);
    this.cursor = cur;
  }
  async listen(
    handle: (message: any) => Promise<void>,
    filters = "",
    count = Infinity,
  ) {
    let delivered = 0;
    for (let i = 0; i < 4; i++) {
      const controller = new AbortController();
      try {
        const r = await fetch(this.base + "stream" + filters, {
          headers: {
            Authorization: "Bearer " + this.key,
            ...(this.cursor ? { "Last-Event-ID": this.cursor } : {}),
          },
          signal: controller.signal,
        });
        if (!r.ok || !r.body)
          throw Error(
            "Stream HTTP " + r.status + " · check authorization or resync",
          );
        const reader = r.body.pipeThrough(new TextDecoderStream()).getReader();
        let buffer = "";
        while (true) {
          const { done, value } = await reader.read();
          if (done) break;
          buffer += value;
          const lines = buffer.split("\n");
          buffer = lines.pop() || "";
          for (const line of lines) {
            if (line.startsWith("event: resync"))
              throw Error("Resync snapshot and corrections");
            if (!line.startsWith("data: ")) continue;
            const msg = JSON.parse(line.slice(6));
            if (!this.seen.has(msg.delivery_id)) {
              await handle(msg);
              this.seen.add(msg.delivery_id);
              delivered++;
            }
            this.checkpoint(msg.cursor);
            if (delivered === count) return;
          }
        }
      } catch (e) {
        if (!(e instanceof TypeError) || i === 3) throw e;
      } finally {
        controller.abort();
      }
      await new Promise((done) => setTimeout(done, 300 * 2 ** i));
    }
    throw Error("Stream interrupted. Resume from saved cursor");
  }
}
