"""Di che colore e' ogni punto di una monoposto: il pezzo di shader che le due
viste (`vista3d` e `shader3d`) hanno in comune.

La tela della squadra la dipinge `livree`, con queste stesse misure: i due
fianchi uno sopra l'altro, la vista dall'alto, le due ali, e in fondo una riga
di servizio con le scritte della gomma, le cifre dei numeri di gara, le tinte
di halo, casco, tuta e cerchi e lo scudo dell'ala davanti. Tutto nella stessa immagine, cosi' alla scheda
non serve nessun'altra tela.

Per ogni macchina arrivano anche tre numeri (`i_extra`): il numero di gara (con
100 in piu' per la seconda macchina della squadra, che per regolamento ha la
telecamera gialla), l'angolo delle ruote, e quanto girano in fretta - forte,
le scritte sulla spalla e le razze diventano una striscia.
"""

VS_AUTO = """
#version 330
uniform mat4 mvp; uniform float scala; uniform vec2 ruote;
in vec3 in_pos; in vec3 in_nor; in float in_parte;
in vec3 i_pos; in vec3 i_fwd; in vec3 i_col; in vec3 i_col2; in float i_stile; in vec3 i_gomma;
in float i_livrea; in vec3 i_extra;
out vec3 v_pos; out vec3 v_nor; out vec3 v_loc; flat out int v_parte; out vec3 v_nloc;
out vec3 v_col; out vec3 v_col2; flat out int v_stile; out vec3 v_gomma; flat out int v_livrea;
flat out vec3 v_extra;
void main() {
    vec3 f = normalize(i_fwd);
    vec3 r = normalize(vec3(-f.z, 0.0, f.x));
    vec3 u = normalize(cross(r, f));
    vec3 p = in_pos, n = in_nor;
    v_parte = int(in_parte + 0.5);
    if (v_parte == 3 || v_parte == 4) {     // gomma e cerchio girano sul mozzo
        vec2 c = vec2(sign(p.x) * ruote.x, ruote.y), d = p.xy - c;
        float co = cos(i_extra.y), se = sin(i_extra.y);
        p.xy = c + vec2(d.x * co + d.y * se, d.y * co - d.x * se);
        n.xy = vec2(n.x * co + n.y * se, n.y * co - n.x * se);
    }
    vec3 w = i_pos + (f * p.x + u * p.y + r * p.z) * scala;
    gl_Position = mvp * vec4(w, 1.0);
    v_pos = w;
    v_nor = f * n.x + u * n.y + r * n.z;
    v_loc = p;
    v_col = i_col; v_col2 = i_col2; v_stile = int(i_stile + 0.5); v_gomma = i_gomma;
    v_nloc = n; v_livrea = int(i_livrea + 0.5) - 1; v_extra = i_extra;
}
"""

LIVREA = """// dove sono le ruote: mezzo passo, e il raggio
uniform vec2 ruote;
flat in vec3 v_extra;

// Quale pezzo della tela tocca a questo punto: 0 e 1 i fianchi, 2 dall'alto,
// 3 l'ala dietro, 4 quella davanti, 5 lo scudo in fondo all'ala davanti (che
// di profilo sta davanti al muso, e vuole il suo posto). Le misure sono quelle
// di `livree`.
int faccia(vec3 p, vec3 n) {
    if (ruote.x > 1.6 && p.x > 2.05 && abs(p.z) > 0.825) return 5;
    if (ruote.x > 1.6 && abs(n.y) > 0.5) {
        if (p.x < -2.105 && p.y > 0.675 && abs(p.z) < 0.4875) return 3;
        if (p.x > 2.05 && p.y < 0.40 && abs(p.z) > (p.x < 2.45 ? 0.200 : 0.139)) return 4;
    }
    if (ruote.x < 1.6 && p.x < -2.14 && p.y > 0.66 && abs(p.z) < 0.60 && abs(n.y) > 0.5) return 3;
    if (abs(n.y) > 0.72) return 2;
    // il lato lo dice la faccia, non la posizione: la faccia interna di una
    // paratia destra guarda a sinistra, e da sinistra si legge
    return n.z >= 0.0 ? 0 : 1;
}
vec2 tela(int k, vec3 p, float su) {
    float u = (p.x + 2.9) / 5.9;
    if (k == 0) return vec2(u, (1.0 - p.y / 1.1) * 0.28125);
    if (k == 1) return vec2(1.0 - u, 0.28125 + (1.0 - p.y / 1.1) * 0.28125);
    if (k == 2) return vec2(u, 0.5625 + (p.z + 0.8) / 1.6 * 0.25);
    // le ali si leggono da dove si guardano: il dorso dal davanti, il ventre
    // di quella dietro da chi insegue
    if (k == 3) {
        float s = ruote.x > 1.6 ? (p.x + 2.405) / 0.21 : (p.x + 2.47) / 0.31;
        float t = ruote.x > 1.6 ? p.z / 0.98 : p.z / 1.20;
        return vec2(0.25 - su * 0.5 * t, 0.8125 + clamp(s, 0.02, 0.98) / 12.0);
    }
    if (k == 5) {
        float q = clamp((p.x - 2.08) / 0.75, 0.01, 0.99);
        return vec2((1664.0 + 384.0 * (su > 0.0 ? q : 1.0 - q)) / 2048.0,
                    (1376.0 + 160.0 * clamp((0.365 - p.y) / 0.325, 0.01, 0.99)) / 1536.0);
    }
    // davanti la scritta sta sul primo flap, che arretra verso l'esterno
    float s = ruote.x > 1.6 ? (p.x - 2.609 + 0.200 * pow(abs(p.z) / 0.86, 1.5)) / 0.160 : 0.5;
    return vec2(0.75 - 0.5 * p.z / 1.72, 0.8125 + clamp(s, 0.11, 0.98) / 12.0);
}
// Legge la tela in `uv`, che fra un punto e l'altro dello schermo si sposta di
// gx e gy. Il livello si sceglie qui: dove una faccia finisce e ne comincia
// un'altra la scheda lo sbaglierebbe, e resta una riga di puntini. Si prende la
// media fra i due versi, un poco piu' nitida, se no di taglio e' tutto molle.
vec3 leggi(vec2 uv, vec2 gx, vec2 gy) {
    vec2 m = vec2(textureSize(livree, 0).xy);
    float a = max(dot(gx * m, gx * m), 1e-8), b = max(dot(gy * m, gy * m), 1e-8);
    return textureLod(livree, vec3(uv, float(v_livrea)), max(0.0, 0.25 * log2(a * b) - 0.25)).rgb;
}
// la tinta di servizio numero k: halo, casco, tuta, bordo e disco dei cerchi
vec3 tinta(int k) {
    return textureLod(livree, vec3((float(k) * 80.0 + 40.0) / 2048.0, 1496.0 / 1536.0,
                                   float(v_livrea)), 0.0).rgb;
}
// il numero di gara nel riquadro q (0..1, dall'alto a sinistra)
float cifre(vec2 q, vec2 dx, vec2 dy) {
    int n = int(mod(v_extra.x + 0.5, 100.0));
    if (n == 0 || q.x < 0.0 || q.x >= 1.0 || q.y < 0.0 || q.y >= 1.0) return 0.0;
    float d, x;
    if (n < 10) {
        x = q.x * 2.0 - 0.5;
        if (x < 0.0 || x >= 1.0) return 0.0;
        d = float(n);
    } else {
        d = q.x < 0.5 ? float(n / 10) : float(n - n / 10 * 10);
        x = fract(q.x * 2.0);
    }
    vec2 k = vec2(128.0 / 2048.0, 160.0 / 1536.0);
    return leggi(vec2((1024.0 + (d + 0.03 + x * 0.94) * 64.0) / 2048.0, (1378.0 + q.y * 156.0) / 1536.0),
                 dx * k, dy * k).r;
}
// La livrea: dove va la seconda tinta dipende dallo schema della squadra
vec3 livrea(out float lucido) {
    vec3 p = v_loc;
    lucido = 0.0;
    bool dipinta = v_livrea >= 0;
    vec3 px = dFdx(p), py = dFdy(p);
    if (v_parte == 2) {  // carbonio
        lucido = 0.25;
        return vec3(0.045, 0.048, 0.055);
    }
    if (v_parte == 3) {  // gomma: sulla spalla le scritte, col colore della mescola
        vec2 d = vec2(p.x - sign(p.x) * ruote.x, p.y - ruote.y);
        float r = length(d) / ruote.y;
        vec3 nera = vec3(0.105, 0.105, 0.110);
        if (abs(v_nloc.z) < 0.55 || r < 0.70 || r > 0.925 || p.z * v_nloc.z < 0.0) return nera;
        if (!dipinta) return r > 0.745 && r < 0.845 ? v_gomma : nera;
        float verso = p.z > 0.0 ? -1.0 : 1.0;
        float a = (atan(d.y, d.x) + v_extra.y) * verso / 3.1415927;
        float k = verso / (3.1415927 * dot(d, d));
        vec2 gx = vec2((d.x * px.y - d.y * px.x) * k * 0.5, -dot(d, px.xy) / (length(d) * ruote.y * 0.225) * 0.052);
        vec2 gy = vec2((d.x * py.y - d.y * py.x) * k * 0.5, -dot(d, py.xy) / (length(d) * ruote.y * 0.225) * 0.052);
        vec3 s = leggi(vec2(fract(a) * 0.5, (1379.0 + (0.925 - r) / 0.225 * 74.0) / 1536.0), gx, gy);
        // in velocita' resta l'anello: la media delle scritte lungo il giro
        float anello = smoothstep(0.735, 0.755, r) * (1.0 - smoothstep(0.865, 0.885, r));
        s.r = mix(s.r, anello * 0.42, v_extra.z);
        s.g = mix(s.g, 0.0, v_extra.z);
        return mix(mix(nera, vec3(0.62), s.g), v_gomma, s.r);
    }
    if (v_parte == 4) {  // cerchio
        lucido = 0.25;
        if (!dipinta) return mix(vec3(0.22), vec3(0.13), v_extra.z * 0.55);
        // il bordo porta il colore della squadra, le razze (o la scodella) il loro
        vec2 d = vec2(p.x - sign(p.x) * ruote.x, p.y - ruote.y);
        float bordo = smoothstep(0.545, 0.560, length(d) / ruote.y);
        return mix(tinta(4), tinta(3), bordo);
    }
    if (v_parte == 6) {  // halo
        lucido = 0.5;
        return dipinta ? tinta(0) : vec3(0.08, 0.08, 0.09);
    }
    if (v_parte == 7) {  // la visiera
        lucido = 1.0;
        return vec3(0.10, 0.09, 0.12);
    }
    if (v_parte == 8) {  // metallo nudo: scarico, dadi, dischi
        lucido = 0.3;
        return vec3(0.46, 0.44, 0.42);
    }
    if (v_parte == 9) {  // lo specchio
        lucido = 1.0;
        return vec3(0.55, 0.58, 0.62);
    }
    if (v_parte == 10) return ruote.x > 1.6 ? vec3(0.62, 0.05, 0.05) : vec3(1.0, 0.13, 0.09);  // le luci rosse
    if (v_parte == 13) return vec3(0.22, 0.95, 0.86);  // le luci della GEN4
    if (v_parte == 11) return dipinta ? tinta(2) : v_col2;
    if (v_parte == 12) {  // la telecamera: gialla sulla seconda macchina
        lucido = 0.4;
        return v_extra.x > 100.0 ? vec3(0.92, 0.95, 0.10) : vec3(0.06);
    }
    if (v_parte == 5) {
        // ogni pilota ha il suo casco: la tinta della squadra, e un disegno e
        // un secondo colore che vengono dal suo numero
        lucido = 0.8;
        vec3 base = dipinta ? tinta(1) : v_col2;
        float n = mod(v_extra.x, 100.0);
        vec3 due = 0.55 + 0.45 * cos(6.2831853 * (n * 0.137 + vec3(0.0, 0.33, 0.67)));
        float x = p.x - (ruote.x > 1.6 ? 0.170 : 0.065);
        float quale = mod(n, 3.0), y = p.y - (ruote.x > 1.6 ? 0.805 : 0.752);
        float dis = quale < 0.5 ? step(abs(p.z), 0.030)
                  : quale < 1.5 ? step(abs(y - 0.075 - x * 0.18), 0.022)
                                : step(0.02, y) * step(0.0, sin(x * 38.0 + abs(p.z) * 30.0));
        vec3 c = mix(base, due, dis);
        return mix(c, vec3(0.93), step(y, -0.075));
    }
    lucido = 0.75;
    if (dipinta) {
        vec3 n = normalize(v_nloc);
        int k = faccia(p, n);
        // sullo scudo conta da che parte si guarda, sulle ali se da sopra o sotto
        float su = (k == 5 ? n.z : n.y) >= 0.0 ? 1.0 : -1.0;
        vec2 uv = tela(k, p, su);
        vec3 c = leggi(uv, tela(k, p + px, su) - uv, tela(k, p + py, su) - uv);
        if (v_extra.x > 0.5) {
            float m = 0.0;
            float x0 = ruote.x > 1.6 ? 2.330 : 2.020;
            if (k == 2 && abs(p.z) < 0.085 && p.x > x0 && p.x < x0 + 0.17)
                m = cifre(vec2(0.5 - p.z / 0.17, (p.x - x0) / 0.17), vec2(-px.z / 0.17, px.x / 0.17),
                          vec2(-py.z / 0.17, py.x / 0.17));
            // e sul fianco, in alto sul cofano dietro alla presa d'aria
            vec2 o = ruote.x > 1.6 ? vec2(-0.52, 0.835) : vec2(-0.365, 0.800);
            if (k < 2 && abs(p.z) < 0.24 && abs(p.x - o.x) < 0.13 && p.y > o.y) {
                float v = k == 0 ? 1.0 : -1.0;
                m = cifre(vec2(0.5 + v * (p.x - o.x) / 0.21, 1.0 - (p.y - o.y) / 0.15),
                          vec2(v * px.x / 0.21, -px.y / 0.15), vec2(v * py.x / 0.21, -py.y / 0.15));
            }
            c = mix(c, dot(c, vec3(0.3, 0.6, 0.1)) > 0.45 ? vec3(0.04) : vec3(0.96), m);
        }
        return c;
    }
    vec3 c = v_col;
    float due = 0.0;
    if (v_stile == 0) {  // punta e cofano nella seconda tinta
        due = step(2.25, p.x) + step(0.80, p.y) * step(p.x, -0.2);
    } else if (v_stile == 1) {  // una fascia diagonale lungo i fianchi
        due = step(abs(p.x * 0.55 + p.y - 0.55), 0.09);
    } else if (v_stile == 2) {  // pance e ali della seconda tinta
        due = float(abs(p.z) > 0.30);
    } else {  // meta' davanti e meta' dietro
        due = smoothstep(-0.2, -0.1, -p.x - p.y * 0.4);
    }
    return mix(c, v_col2, clamp(due, 0.0, 1.0));
}
"""
