"""Gli shader della vista 3D realistica (vedi `vista_viva`).

Sono in GLSL 3.30, lo stesso della vista di prima: gira su Windows, su Linux e sul
Mac. I colori della scena sono lineari e vanno oltre l'1; diventano quelli dello
schermo solo nella passata finale. I pezzi comuni - luce, rumori, livrea - si
incollano dove uno shader scrive @NOME@.

Con `LEGGERA` definito (vedi `leggera`) gli stessi shader fanno la meta' dei conti:
serve alle schede integrate, che hanno pochi nuclei e la memoria lenta del portatile.
I rumori si leggono da una tela gia' calcolata invece di rifarli a ogni punto, le ombre
si guardano in quattro punti invece di dodici, le foto a una scala sola.
"""
from __future__ import annotations

# La luce, comune a tutto: il cielo che riflette e rischiara, il sole con tre mappe
# d'ombra dalla piu' fine alla piu' larga, le torri faro di notte, l'aria che sfuma lontano.
LUCE = """uniform vec3 sun;
uniform vec3 sun_col;
uniform vec3 eye;
uniform float bagnato;
uniform float notte;
uniform float foschia;
uniform sampler2D cielo_tex;
uniform sampler2D irr_tex;
uniform sampler2DShadow o0;
uniform sampler2DShadow o1;
uniform sampler2DShadow o2;
uniform mat4 c0;
uniform mat4 c1;
uniform mat4 c2;
uniform sampler2D dist_tex;
uniform vec4 dist_box;
vec3 lin(vec3 c) { return pow(max(c, 0.0), vec3(2.2)); }
vec2 eq(vec3 d) {
    return vec2(atan(d.x, -d.z) / 6.2831853 + 0.5, acos(clamp(d.y, -1.0, 1.0)) / 3.1415927);
}
vec3 cielo(vec3 d, float lod) { return textureLod(cielo_tex, eq(d), lod).rgb; }
float dpista(vec2 p) { return texture(dist_tex, (p - dist_box.xy) / dist_box.zw).r; }
const vec2 PO[12]
    = vec2[](vec2(-.326, -.406), vec2(-.840, -.074), vec2(-.696, .457), vec2(-.203, .621),
             vec2(.962, -.195), vec2(.473, -.480), vec2(.519, .767), vec2(.185, -.893),
             vec2(.507, .064), vec2(.896, .412), vec2(-.322, -.933), vec2(-.792, -.598));
#ifdef LEGGERA
float pcf(sampler2DShadow t, vec3 q, float r, float b) {
    vec2 tx = 0.75 / vec2(textureSize(t, 0));
    q.z -= b * 3.0;             // i punti dell'ombra sono piu' grossi, e si pungono da soli
    return 0.25 * (texture(t, q + vec3(tx.x, tx.y, 0.0)) + texture(t, q + vec3(-tx.x, tx.y, 0.0))
                   + texture(t, q + vec3(tx.x, -tx.y, 0.0)) + texture(t, q - vec3(tx.x, tx.y, 0.0)));
}
#else
float pcf(sampler2DShadow t, vec3 q, float r, float b) {
    float a = fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5) * 6.283;
    mat2 R = mat2(cos(a), sin(a), -sin(a), cos(a));
    float s = 0.0;
    vec2 tx = r / vec2(textureSize(t, 0));
    for (int i = 0; i < 12; i++) s += texture(t, vec3(q.xy + R * PO[i] * tx, q.z - b));
    return s / 12.0;
}
#endif
bool dentro(vec3 q) { return all(greaterThan(q, vec3(0.01))) && all(lessThan(q, vec3(0.99))); }
float ombra(vec3 p, vec3 n) {
    vec3 q = (c0 * vec4(p + n * 0.03, 1.0)).xyz * 0.5 + 0.5;
    if (dentro(q)) return pcf(o0, q, 2.0, 0.00025);
    q = (c1 * vec4(p + n * 0.15, 1.0)).xyz * 0.5 + 0.5;
    if (dentro(q)) return pcf(o1, q, 1.8, 0.0004);
    q = (c2 * vec4(p + n * 0.6, 1.0)).xyz * 0.5 + 0.5;
    if (dentro(q)) return pcf(o2, q, 1.5, 0.0012);
    return 1.0;
}
float ggx(vec3 N, vec3 V, vec3 L, float r) {
    vec3 H = normalize(V + L);
    float a = r * r, a2 = a * a;
    float nh = max(dot(N, H), 0.0), nv = max(dot(N, V), 1e-3), nl = max(dot(N, L), 0.0);
    float d = nh * nh * (a2 - 1.0) + 1.0;
    float D = a2 / (3.14159 * d * d);
    float k = a * 0.5 + 0.02;
    return D / (4.0 * mix(nv, 1.0, k) * mix(nl, 1.0, k)) * nl;
}
vec3 envb(vec3 F0, float r, float nv) {
    vec4 q = r * vec4(-1.0, -0.0275, -0.572, 0.022) + vec4(1.0, 0.0425, 1.04, -0.04);
    float a004 = min(q.x * q.x, exp2(-9.28 * nv)) * q.x + q.y;
    vec2 AB = vec2(-1.04, 1.04) * a004 + q.zw;
    return F0 * AB.x + AB.y;
}
// di notte: la pista sotto le torri faro, bianca e senza ombre nette, che cala allontanandosi
float torri(vec3 p) {
    float d = dpista(p.xz);
    return notte * (0.07 + 2.3 * exp(-pow(d / 30.0, 1.6)) * exp(-max(p.y - 40.0, 0.0) / 30.0));
}
vec3 luce(vec3 p, vec3 a, vec3 N, vec3 V, float r, float metal, float ao, float F, float om) {
    vec3 F0 = mix(vec3(F), a, metal);
    vec3 dif = a * (1.0 - metal);
    float nv = max(dot(N, V), 0.001);
    vec3 c = dif * texture(irr_tex, eq(N)).rgb * ao;
    c += (dif * max(dot(N, sun), 0.0) / 3.14159 * 3.14159
          + F0 / F * F * ggx(N, V, sun, max(r, 0.09)))
         * sun_col * om;
    vec3 R = reflect(-V, N);
    R.y = abs(R.y) * 0.98 + 0.02;
    vec3 E = envb(F0, r, nv);
    c += cielo(R, 1.0 + r * 7.0) * E * ao * clamp(F / 0.03, 0.0, 1.0);
    if (notte > 0.5) {
        float t = torri(p);
        vec3 lc = vec3(1.0, 0.96, 0.90) * 1.15;
        c += dif * lc * t * (0.55 + 0.45 * N.y + 0.25 * abs(N.x));
        for (int i = 0; i < 4; i++) {
            vec3 L = normalize(vec3(cos(float(i) * 1.57 + 0.5), 0.9, sin(float(i) * 1.57 + 0.5)));
            c += F0 * ggx(N, V, L, max(r, 0.12)) * lc * t * 0.45;
        }
    }
    return c;
}
vec3 aria(vec3 c, vec3 p) {
    vec3 d = p - eye;
    float L = length(d);
    d /= max(L, 1e-3);
    float f = 1.0 - exp(-pow(L * foschia, 1.15));
    vec3 h = cielo(normalize(vec3(d.x, 0.05, d.z)), 5.0);
    h += sun_col * 0.10 * pow(max(dot(d, sun), 0.0), 6.0);
    return mix(c, h, f);
}
"""

# Rumori: macchie e grana, senza immagini.
RUMORI = """float h21(vec2 p) {
    p = fract(p * vec2(123.34, 456.21));
    p += dot(p, p + 45.32);
    return fract(p.x * p.y);
}
#ifdef LEGGERA
// la tela di `rumori()`: nel rosso il rumore semplice, nel verde quello a quattro ottave
uniform sampler2D rumori_tex;
float rum(vec2 p) { return texture(rumori_tex, p / 64.0).r; }
float fbm(vec2 p) { return texture(rumori_tex, p / 64.0).g; }
#else
float rum(vec2 p) {
    vec2 i = floor(p);
    vec2 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(h21(i), h21(i + vec2(1, 0)), f.x),
               mix(h21(i + vec2(0, 1)), h21(i + vec2(1, 1)), f.x), f.y);
}
float fbm(vec2 p) {
    float v = 0.0, a = 0.5;
    for (int i = 0; i < 4; i++) {
        v += a * rum(p);
        p = p * 2.03 + 17.1;
        a *= 0.5;
    }
    return v;
}
#endif
"""

# La campagna lontana, a poderi, e le foto dei materiali.
CAMPI = """// La campagna vista dal satellite: appezzamenti rettangolari, ognuno col suo
// raccolto, orientati a zone come le vecchie divisioni dei poderi, con le
// siepi e le capezzagne lungo i confini.
vec3 campi(vec2 p, vec3 prato) {
    vec2 zona = floor(p / 1100.0);
    float ang = h21(zona) * 3.14159;
    mat2 R = mat2(cos(ang), -sin(ang), sin(ang), cos(ang));
    vec2 q = R * p;
    vec2 misura = vec2(210.0, 130.0) * (0.8 + 0.4 * h21(zona + 1.3));
    vec2 cella = floor(q / misura);
    vec2 f = fract(q / misura);
    float taglio = 0.3 + 0.4 * h21(cella + 3.3);
    float parte = step(taglio, f.x);
    float id = h21(cella * 1.7 + parte * 11.0 + zona * 5.1);
    vec3 c;
    if (id < 0.34) c = prato * vec3(1.02, 1.04, 0.96);
    else if (id < 0.50)
        c = vec3(0.55, 0.58, 0.32);
    else if (id < 0.64)
        c = vec3(0.70, 0.64, 0.42);
    else if (id < 0.76)
        c = vec3(0.50, 0.43, 0.32);
    else if (id < 0.90)
        c = vec3(0.34, 0.44, 0.22);
    else
        c = vec3(0.62, 0.57, 0.40);
    float solchi = sin(q.y * (1.2 + id * 1.5));
    c *= 0.95 + 0.05 * solchi;
    c *= 0.88 + 0.24 * fbm(p / 70.0);
    float bx = min(min(f.x, 1.0 - f.x), abs(f.x - taglio)) * misura.x;
    float by = min(f.y, 1.0 - f.y) * misura.y;
    vec2 fz = fract(p / 1100.0);
    float bz = min(min(fz.x, 1.0 - fz.x), min(fz.y, 1.0 - fz.y)) * 1100.0;
    float bordo = min(min(bx, by), bz);
    float siepe = (1.0 - smoothstep(1.2, 3.0, bordo)) * step(0.35, rum(p / 9.0));
    c = mix(c, vec3(0.15, 0.24, 0.11), siepe * 0.85);
    c = mix(c, vec3(0.55, 0.52, 0.45), (1.0 - smoothstep(1.5, 3.5, bz)) * 0.8);
    return c;
}

// La foto del materiale `s` sopra al colore del pittore: la foto porta il
// dettaglio (i sassolini dell'asfalto, i fili d'erba), il pittore la tinta e le
// variazioni grandi. Due scale mescolate a macchie, perche' la ripetizione non
// si veda.
vec3 foto(int s, vec2 p, vec3 base, float forza) {
    if (con_foto < 0.5 || mat_c[s] < 0.5) return base;
    float m = mat_metri[s];
    vec2 uv = p / m;
#ifdef LEGGERA
    if (s == 0) g_rilievo = texture(mat_nor, vec3(uv, 0.0)).rgb * 2.0 - 1.0;
    g_foto = forza;
    vec3 u = texture(mat_col, vec3(uv, float(s))).rgb;
    return mix(base, base * clamp(u / mat_media[s], 0.0, 2.5), forza);
#else
    vec2 uv2 = p / (m * 2.7) + vec2(0.37, 0.61);
    float k = smoothstep(0.35, 0.65, rum(p / (m * 7.0)));
    vec3 t = mix(texture(mat_col, vec3(uv, float(s))).rgb,
                 texture(mat_col, vec3(uv2, float(s))).rgb, k * 0.55);
    g_rilievo = mix(texture(mat_nor, vec3(uv, float(s))).rgb,
                    texture(mat_nor, vec3(uv2, float(s))).rgb, k * 0.55)
                    * 2.0
                - 1.0;
    g_rug = texture(mat_rug, vec3(uv, float(s))).r;
    g_foto = forza;
    return mix(base, base * clamp(t / mat_media[s], 0.0, 2.5), forza);
#endif
}
"""

# La livrea: dove cade un punto della macchina sulla tela della squadra.
LIVREA = """// dove sono le ruote: mezzo passo, e il raggio
uniform vec2 ruote;
// Dove cade questo punto della macchina sulla tela della livrea: i due
// fianchi, la vista da sopra, le ali. Le misure sono quelle di `livree`.
vec2 tela(vec3 p, vec3 n) {
    float u = (p.x + 2.9) / 5.9;
    if (p.x < -2.26 && p.y > 0.78 && abs(n.y) > 0.5)
        return vec2((p.z + 0.5) / 1.0,
                    (768.0 + (1.0 - clamp((p.x + 2.76) / 0.5, 0.0, 1.0)) * 128.0) / 1024.0);
    if (p.x > 2.28 && p.y < 0.24 && abs(n.y) > 0.5 && abs(p.z) > 0.2)
        return vec2(0.25 + 0.5 * (p.z + 0.95) / 1.9,
                    (896.0 + (1.0 - clamp((p.x - 2.3) / 0.7, 0.0, 1.0)) * 128.0) / 1024.0);
    if (abs(n.y) > 0.72) return vec2(u, (384.0 + (p.z + 1.0) * 0.5 * 384.0) / 1024.0);
    float v = (1.0 - p.y / 1.1) * 384.0 / 1024.0;
    // il lato lo dice la faccia, non la posizione: la faccia interna di una
    // paratia destra guarda a sinistra, e da sinistra si legge
    return n.z >= 0.0 ? vec2(u * 0.5, v) : vec2(0.5 + (1.0 - u) * 0.5, v);
}

// La livrea: dove va la seconda tinta dipende dallo schema della squadra
vec3 livrea(out float lucido) {
    vec3 p = v_loc;
    lucido = 0.0;
    if (v_parte == 2) {
        lucido = 0.25;
        return vec3(0.045, 0.048, 0.055);
    }                    // carbonio
    if (v_parte == 3) {  // gomma
        // sulla spalla, la fascia colorata della mescola montata
        float r = length(vec2(p.x - sign(p.x) * ruote.x, p.y - ruote.y)) / ruote.y;
        if (abs(p.z) > 0.66 && r > 0.738 && r < 0.845) return v_gomma;
        return vec3(0.035, 0.035, 0.038);
    }
    if (v_parte == 4) {
        lucido = 0.55;
        return vec3(0.16, 0.16, 0.17);
    }  // cerchio
    if (v_parte == 6) {
        lucido = 0.3;
        return vec3(0.08, 0.08, 0.09);
    }  // halo
    if (v_parte == 5) {
        lucido = 0.8;
        return mix(v_col2, vec3(0.95), 0.35 * step(0.86, p.y));
    }
    lucido = 0.75;
    if (v_livrea >= 0)
        return texture(livree, vec3(tela(p, normalize(v_nloc)), float(v_livrea))).rgb;
    vec3 c = v_parte == 1 ? mix(v_col, v_col2, 0.0) : v_col;
    float due = 0.0;
    if (v_stile == 0) {  // punta e cofano nella seconda tinta
        due = step(2.25, p.x) + step(0.80, p.y) * step(p.x, -0.2);
    } else if (v_stile == 1) {  // una fascia diagonale lungo i fianchi
        due = step(abs(p.x * 0.55 + p.y - 0.55), 0.09);
    } else if (v_stile == 2) {  // pance e ali della seconda tinta
        due = float(v_parte == 1);
    } else {  // meta' davanti e meta' dietro
        due = smoothstep(-0.2, -0.1, -p.x - p.y * 0.4);
    }
    return mix(c, v_col2, clamp(due, 0.0, 1.0));
}
"""

# Il mondo fermo: pista, terreno, barriere, palazzi, tribune.
VS_MONDO = """#version 330
uniform mat4 mvp;
in vec3 in_pos;
in vec3 in_nor;
in vec3 in_col;
in float in_glow;
in float in_mat;
in float in_par;
in float in_aux;
out vec3 v_pos;
out vec3 v_nor;
out vec3 v_col;
out float v_glow;
flat out int v_mat;
out float v_par;
out float v_aux;
void main() {
    gl_Position = mvp * vec4(in_pos, 1.0);
    v_pos = in_pos;
    v_nor = in_nor;
    v_col = in_col;
    v_glow = in_glow;
    v_mat = int(in_mat + 0.5);
    v_par = in_par;
    v_aux = in_aux;
}
"""

# Le ombre del mondo: solo la posizione.
VS_OMBRA = """#version 330
uniform mat4 mvp;
in vec3 in_pos;
void main() { gl_Position = mvp * vec4(in_pos, 1.0); }
"""

# Per le mappe d'ombra: conta solo la profondita'.
FS_VUOTO = """#version 330
void main() {}
"""

# Il pittore: i materiali per numero (vedi circuito3d e pista3d). L'ultimo canale del
# colore e' la distanza dalla camera, negativa dove l'asfalto e' bagnato: la usano
# l'occlusione, i riflessi e la messa a fuoco.
FS_MONDO = """#version 330
in vec3 v_pos;
in vec3 v_nor;
in vec3 v_col;
in float v_glow;
flat in int v_mat;
in float v_par;
in float v_aux;
out vec4 frag;
@LUCE@
uniform sampler2DArray mat_col;
uniform sampler2DArray mat_nor;
uniform sampler2DArray mat_rug;
uniform float con_foto;
uniform vec3 mat_media[6];
uniform float mat_metri[6];
uniform float mat_c[6];
uniform sampler2DArray cart_tex;
uniform sampler2D erba_tex;
uniform int stile;
uniform float riva;
uniform float tempo;
uniform float secco;
vec3 g_rilievo = vec3(0.0, 0.0, 1.0);
float g_rug = 1.0;
float g_foto = 0.0;
@RUMORI@
@CAMPI@
vec3 erba(vec2 p, float d, float vic) {
    float g = fbm(p / 23.0), g2 = fbm(p / 3.1 + 7.0), g3 = fbm(p / 160.0);
    vec3 c = mix(vec3(0.060, 0.105, 0.022), vec3(0.115, 0.155, 0.040), g);
    c = mix(c, vec3(0.21, 0.19, 0.075), smoothstep(0.50, 0.85, g2 * 0.55 + g3 * 0.55) * secco);
    float str = smoothstep(-0.15, 0.15, sin(d * 0.9));
    c *= mix(1.0, 0.86 + 0.26 * str, exp(-d / 45.0));
    vec3 t = lin(texture(erba_tex, p / 2.6).rgb) / 0.045;
    vec3 t2 = lin(texture(erba_tex, p.yx / 9.7).rgb) / 0.045;
    float l = dot(t, vec3(.33)), l2 = dot(t2, vec3(.33));
    return c * mix(1.0, clamp(l, 0.35, 2.0), 0.75) * mix(1.0, clamp(l2, 0.4, 1.8), 0.5);
}
float righe(float x, float c, float w) {
    float f = fwidth(x) + 1e-4;
    return 1.0 - smoothstep(w, w + f, abs(x - c));
}
void main() {
    vec3 N = normalize(v_nor), V = normalize(eye - v_pos);
    vec2 p = v_pos.xz;
    float dist = length(eye - v_pos);
    float r = 0.85, met = 0.0, F = 0.04, ao = 1.0, bagna = 0.0;
    vec3 a = lin(v_col) * 0.9, em = vec3(0.0);
    float vic = 1.0 - smoothstep(30.0, 160.0, dist);
    int m = v_mat;
    if (m == 1 || m == 29) {
        float d = dpista(p);
        a = erba(p, d, vic);
        r = 0.95;
        F = 0.02;
        if (m == 1) {
            if (stile != 2) {
                if (v_par > 300.0) {
                    vec3 k = lin(campi(p, vec3(0.42, 0.50, 0.26))) * 0.55;
                    a = mix(a, k * (0.7 + 0.6 * fbm(p / 3.0)), smoothstep(300.0, 520.0, v_par));
                }
            } else
                a = mix(a, vec3(0.55, 0.45, 0.28),
                        smoothstep(0.48, 0.66, fbm(p / 70.0)) * smoothstep(25.0, 70.0, v_par));
            // sotto agli alberi terra scura; da lontano, dove gli alberi veri
            // finiscono, il colore delle chiome, a palle di luce e d'ombra
            float chiome = smoothstep(250.0, 900.0, dist);
            vec3 sotto = vec3(0.030, 0.034, 0.014) * (0.6 + 0.9 * fbm(p / 1.7));
            vec3 sopra = vec3(0.060, 0.098, 0.028) * (0.45 + 1.1 * fbm(p / 6.0));
            a = mix(a, mix(sotto, sopra, chiome), clamp(v_aux, 0.0, 1.0));
        } else {
            a = mix(
                a, vec3(0.16, 0.13, 0.075),
                smoothstep(0.62, 0.78, fbm(p / 5.0)) * (1.0 - smoothstep(0.0, 3.0, v_par)) * 0.8);
        }
        if (vic > 0.0) {
            vec2 e = vec2(fbm(p * 1.7), fbm(p * 1.7 + 31.0)) - 0.5;
            N = normalize(N + vec3(e.x, 0.0, e.y) * 0.9 * vic);
        }
        a *= 1.0 - 0.35 * bagnato;
    } else if (m == 2) {
        a = lin(foto(3, p, v_col * (0.86 + 0.18 * fbm(p / 25.0)), 1.0));
        r = 0.95;
    } else if (m == 5 || m == 20) {
        float s = v_aux;
        foto(0, p * 1.9, vec3(1.0), 0.8);
        vec2 pg = mat2(0.8, -0.6, 0.6, 0.8) * p;
        vec3 b1_ = lin(texture(mat_col, vec3(p / 1.35, 0.0)).rgb),
             b2_ = lin(texture(mat_col, vec3(pg / 2.1, 0.0)).rgb);
        vec3 b = clamp(max(b1_, b2_) / lin(mat_media[0]), 0.88, 1.8) * 0.9;
        g_rilievo.xy = clamp(g_rilievo.xy, -0.35, 0.35);
        float la = v_par;
        float base = m == 5 ? 0.058 : 0.085;
        a = vec3(base) * vec3(1.0, 1.0, 1.02) * b * (0.82 + 0.36 * fbm(vec2(s / 40.0, la * 2.0)));
        a *= 0.9 + 0.2 * rum(p * 3.0);
        if (m == 5) {
            // strisce della finitrice, gommatura in traiettoria, giunti e rappezzi, frenate
            float col = floor((la + 1.0) * 2.0);
            a *= 0.92 + 0.14 * h21(vec2(col, floor(s / 160.0)));
            a = mix(a, vec3(0.02), righe(fract((la + 1.0) * 2.0), 0.0, 0.002) * 0.25 * vic);
            float lin_g = 0.28 * sin(s / 170.0) + 0.1 * sin(s / 61.0);
            float gom = exp(-pow((la - lin_g) * 2.6, 2.0));
            float solco = exp(-pow((abs(la - lin_g) - 0.105) * 17.0, 2.0));
            a *= 1.0 - 0.34 * gom - 0.24 * solco * (0.6 + 0.4 * rum(vec2(s / 18.0, 3.0)));
            for (int k = 0; k < 3; k++) {
                float seg = floor(s / 90.0) + float(k) * 71.0;
                float h = h21(vec2(seg, 1.7));
                float s0 = fract(s / 90.0);
                float cx = (h - 0.5) * 1.3 + lin_g * .4
                           + (s0 - 0.5) * (h21(vec2(seg, 4.0)) - 0.5) * 0.12;
                float lun = smoothstep(0.1, 0.25, s0)
                            * (1.0 - smoothstep(0.45 + 0.4 * h, 0.5 + 0.45 * h, s0));
                float w = exp(-pow((abs(la - cx) - 0.105) * 75.0, 2.0));
                a *= 1.0
                     - 0.38 * w * (0.6 + 0.4 * rum(vec2(la * 160.0, 1.0))) * lun
                           * step(0.35, h21(vec2(seg, 9.0)));
            }
            r = 0.78 - 0.16 * gom;
            // le palline di gomma e la polvere fuori traiettoria
            a = mix(a, vec3(0.10, 0.095, 0.085),
                    smoothstep(0.62, 1.0, abs(la)) * 0.30 * fbm(p * 0.8));
        } else {
            r = 0.85;
            a = mix(a, vec3(0.10, 0.095, 0.085), 0.25 * fbm(p));
            float ar = h21(vec2(floor(s / 60.0), 2.0));
            float sg
                = exp(-pow((fract(la / 3.5 + s / 38.0 + ar) - 0.5) * 34.0, 2.0)) * step(0.72, ar);
            a *= 1.0 - 0.5 * sg;
        }
        N = normalize(N + vec3(g_rilievo.x, 0.0, -g_rilievo.y) * 0.45 * vic);
        // pozze: specchi negli avvallamenti, umido dappertutto
        float poz = smoothstep(0.40, 0.62, fbm(p / 5.5) * 0.7 + fbm(p / 1.3) * 0.3);
        bagna = bagnato * (0.45 + 0.55 * poz);
        a *= mix(1.0, 0.42, bagnato);
        r = mix(r, mix(0.32, 0.06, poz), bagnato);
        N = normalize(mix(N, vec3(0, 1, 0), bagna));
    } else if (m == 21) {
        float s = fract(v_aux / 3.0);
        float b = smoothstep(0.0, 0.04, s) - smoothstep(0.5, 0.54, s);
        a = mix(vec3(0.70), vec3(0.42, 0.018, 0.015), b);
        a *= 0.72 + 0.4 * fbm(vec2(v_aux * 0.8, v_par * 3.0));
        a *= 1.0 - 0.45 * smoothstep(0.35, 0.0, v_par) * fbm(vec2(v_aux / 3.0, 5.0)) * 1.4;
        N = normalize(N + vec3(sin(v_aux * 12.0) * 0.16 * vic, 0.0, 0.0));
        r = mix(0.5, 0.15, bagnato);
    } else if (m == 122) {
        // guard rail a tre onde, con i montanti dietro
        float h = v_par;
        float w = sin((h - 0.05) / 0.32 * 6.2831);
        float buco = step(abs(fract((h - 0.02) / 0.335) - 0.5), 0.455);
        vec3 su = vec3(0, 1, 0);
        N = normalize(N + su * cos((h - 0.05) / 0.32 * 6.2831) * 0.75);
        a = vec3(0.52, 0.54, 0.56) * (0.75 + 0.35 * fbm(vec2(v_aux * 0.6, h * 9.0)));
        a = mix(vec3(0.02), a, buco);
        ao = 0.55 + 0.45 * buco * (0.6 + 0.4 * w);
        float g = fract(v_aux / 4.0);
        a *= 1.0 - 0.55 * righe(g, 0.5, 0.008) * vic;
        a *= 1.0 - 0.35 * smoothstep(0.5, 0.0, h) * fbm(vec2(v_aux * 2.0, h));
        r = 0.42;
        met = 0.65;
    } else if (m == 22) {
        float g = fract(v_aux / 4.0);
        a = vec3(0.50, 0.49, 0.46) * (0.7 + 0.45 * fbm(vec2(v_aux * 0.7, v_par * 2.5)));
        a *= 1.0 - 0.7 * righe(g, 0.5, 0.004);
        a *= 1.0 - 0.45 * smoothstep(0.45, 0.0, v_par) * fbm(vec2(v_aux * 1.3, 2.0)) * 1.5;
        float sp = h21(vec2(floor(v_aux / 24.0), 3.0));
        if (v_par < 0.98 && v_par > 0.14 && sp > 0.35) {
            float vs = dFdx(v_aux) < 0.0 ? -1.0 : 1.0;
            vec2 uv = vec2(fract(vs * v_aux / 8.0), (v_par - 0.14) / 0.84);
            a = lin(texture(cart_tex, vec3(uv.x, 1.0 - uv.y, floor(sp * 7.99))).rgb) * 0.75
                * (0.85 + 0.2 * fbm(vec2(v_aux, v_par * 3.0)));
        }
        r = 0.55;
    } else if (m == 26) {
        float c = length(vec2(fract(v_aux / 0.62) - 0.5, 0.0));
        a = mix(vec3(0.012), vec3(0.45, 0.03, 0.03),
                step(0.8, v_par) * step(v_par, 1.02) * step(0.5, fract(v_aux / 6.0)));
        a *= 0.35 + 1.0 * (1.0 - 2.0 * c * c * 1.8);
        a *= 0.6 + 0.4 * smoothstep(0.03, 0.09, abs(fract(v_par / 0.25) - 0.5));
        r = 0.7;
    } else if (m == 24) {
        // facciata: piani, campate, vetri che riflettono, balconi e zoccolo
        float id = h21(floor(v_col.rg * 91.0) + floor(p / 60.0));
        float hp = mix(3.1, 3.8, id), bw = mix(1.7, 3.4, h21(vec2(id, 2.0)));
        vec2 q = vec2(v_par / bw, v_aux / hp);
        vec2 f = fract(q), ce = floor(q);
        float lod = smoothstep(0.25, 0.7, max(fwidth(q.x), fwidth(q.y)));
        float vet = id > 0.62 ? 1.0 : 0.0;
        vec2 lo = mix(vec2(0.24, 0.24), vec2(0.04, 0.16), vet),
             hi = mix(vec2(0.76, 0.80), vec2(0.96, 0.97), vet);
        float fin = step(lo.x, f.x) * step(f.x, hi.x) * step(lo.y, f.y) * step(f.y, hi.y);
        float fm = (hi.x - lo.x) * (hi.y - lo.y);
        fin = mix(fin, fm, lod);
        if (v_aux < 0.4) fin = 0.0;
        a *= 0.75 + 0.35 * fbm(vec2(v_par / 6.0, v_aux / 4.0));
        a *= 1.0 - 0.18 * righe(f.y, 0.05, 0.03) * (1.0 - lod);
        a = mix(a, vec3(0.025, 0.032, 0.040), fin);
        r = mix(0.8, 0.08, fin);
        F = mix(0.04, 0.09, fin);
        N = normalize(N + (vec3(h21(ce), h21(ce + 3.0), h21(ce + 7.0)) - 0.5) * 0.03 * fin);
        float acc = step(0.68, h21(ce + id * 50.0));
        vec3 lc = mix(vec3(1.0, 0.68, 0.36), vec3(0.75, 0.88, 1.0), step(0.7, h21(ce + 5.0)));
        em = notte * fin * mix(acc, 0.32, lod) * lc * (0.25 + 1.1 * h21(ce + 9.0)) * 0.8;
        if (v_glow > 0.95) em *= 2.5;
    } else if (m == 25) {
        a = lin(texture(cart_tex, vec3(dFdx(v_par) < 0.0 ? 1.0 - v_par : v_par, 1.0 - v_aux,
                                       floor(v_col.r * 8.0 + 0.5)))
                    .rgb)
            * 0.8;
        r = 0.4;
        em = a * notte * 0.9;
    } else if (m == 30) {
        a = vec3(0.9);
        em = vec3(1.0, 0.96, 0.88) * 60.0 * notte;
    } else if (m == 33) {
        // accesa anche di giorno: le lampade e il soffitto di una galleria
        em = lin(v_col) * v_glow;
    } else if (m == 31) {
        a = vec3(mod(floor(v_par * 15.0 * 2.0) + floor(v_aux / 0.5), 2.0) < 0.5 ? 0.75 : 0.03);
    } else if (m == 10) {
        a = lin(foto(2, p, vec3(0.67, 0.65, 0.60) * (0.9 + 0.2 * fbm(p / 6.0)), 1.0));
        a *= 0.75 + 0.4 * h21(floor(p * 9.0)) * vic + 0.2 * (1.0 - vic);
        float sl = sin(p.x * 3.0 + fbm(p / 2.0) * 8.0);
        N = normalize(N + vec3(sl * 0.12, 0, 0));
        r = 0.95;
    } else if (m == 12) {
        a = lin(foto(0, p, vec3(0.36), 0.8));
        r = 0.9;
        bagna = bagnato * 0.3;
    } else if (m == 3) {
        a = lin(foto(4, p, mix(v_col, vec3(0.62, 0.62, 0.59), 0.6) * 0.86
                              * (0.85 + 0.3 * fbm(p / 12.0)), 0.9));
        r = 0.9;
        // fra le case, piazzali e giardini: visto dall'alto un suolo solo
        // sarebbe una spianata di terra
        float dp = dpista(p);
        float verde = smoothstep(0.47, 0.60, fbm(p / 48.0) * 0.8 + fbm(p / 9.0) * 0.2)
                      * smoothstep(22.0, 45.0, dp);
        a = mix(a, erba(p, dp, vic), verde * 0.9);
        vec2 g = abs(fract(p / 4.0) - 0.5);
        a *= 1.0 - 0.15 * step(0.49, max(g.x, g.y)) * vic;
    } else if (m == 6) {
        a = lin(v_col) * (0.75 + 0.35 * fbm(p / 5.0));
        r = 0.7;
    } else if (m == 8) {
        vec2 g = fract(p / vec2(2.8, 13.0));
        a = vec3(0.07) * (0.8 + 0.4 * fbm(p));
        if (g.x < 0.05 && g.y < 0.8) a = vec3(0.6);
    } else if (m == 11) {
        vec2 w = vec2(fbm(p / 2.2 + tempo * 0.08), fbm(p / 2.2 - tempo * 0.06)) - 0.5;
        N = normalize(vec3(w.x * 0.10, 1.0, w.y * 0.10));
        a = vec3(0.012, 0.035, 0.042);
        r = 0.06;
    } else {
        r = 0.6;
        a *= 0.85 + 0.2 * fbm(p * 0.7 + v_pos.y);
    }
    if (riva > 0.5 && (m == 1 || m == 3))
        a = mix(a, vec3(0.42, 0.34, 0.20), smoothstep(-0.45, -0.8, v_pos.y));
    float om = ombra(v_pos, N);
    if (dot(N, V) < 0.0 && m != 1) N = N;
    vec3 c = luce(v_pos, a, N, V, r, met, ao, F, om) + em;
    if (m == 0 && v_glow > 1.05) c += a * v_glow * notte * 0.8;
    else if (m == 0 && v_glow > 0.2 && v_glow < 0.5)
        c += a * v_glow * 0.5;
    c = aria(c, v_pos);
    float s = (bagna > 0.05) ? -1.0 : 1.0;
    frag = vec4(min(c, vec3(60.0)), s * dist);
}
"""

# Le reti e i loro pali, trasparenti; vicino all'obiettivo spariscono, come fuori fuoco.
FS_RETE = """#version 330
in vec3 v_pos;
in vec3 v_nor;
in vec3 v_col;
in float v_glow;
flat in int v_mat;
in float v_par;
in float v_aux;
out vec4 frag;
@LUCE@
void main() {
    float dist = length(eye - v_pos);
    float lente = smoothstep(9.0, 26.0, dist);
    if (v_mat == 32) {
        vec3 k = lin(v_col)
                 * (texture(irr_tex, eq(normalize(v_nor))).rgb
                    + sun_col * max(dot(normalize(v_nor), sun), 0.0) * 0.8 + torri(v_pos));
        frag = vec4(aria(k, v_pos), lente);
        return;
    }
    vec2 q = vec2(v_aux + v_par, v_aux - v_par) / 0.075;
    vec2 w = fwidth(q);
    vec2 f = abs(fract(q) - 0.5);
    float a = max(1.0 - smoothstep(0.0, 1.0, (0.5 - f.x) / max(w.x, 0.05)),
                  1.0 - smoothstep(0.0, 1.0, (0.5 - f.y) / max(w.y, 0.05)));
    float m = 0.17;
    a = mix(a, m, smoothstep(0.25, 0.8, max(w.x, w.y)));
    float cavo = 1.0 - smoothstep(0.02, 0.02 + fwidth(v_par), abs(fract(v_par / 0.8) - 0.5) * 0.8);
    a = max(a * 0.8, cavo * 0.8);
    vec3 c
        = vec3(0.20) * (texture(irr_tex, eq(normalize(v_nor))).rgb + sun_col * 0.35 + torri(v_pos));
    frag = vec4(aria(c, v_pos), a * lente);
}
"""

# Gli alberi, a istanze, con un filo di vento.
VS_PIANTA = """#version 330
uniform mat4 mvp;
uniform float tempo;
in vec3 in_pos;
in vec3 in_nor;
in vec2 in_uv;
in float in_strato;
in float in_ao;
in vec4 i_a;
in vec4 i_b;
out vec3 v_pos;
out vec3 v_nor;
out vec2 v_uv;
flat out int v_strato;
out float v_ao;
flat out float v_tinta;
void main() {
    float c = cos(i_b.y), s = sin(i_b.y);
    mat3 R = mat3(c, 0, s, 0, 1, 0, -s, 0, c);
    vec3 q = R * in_pos * vec3(i_a.w, i_b.x, i_a.w);
    vec3 w = i_a.xyz + q;
    float vento = in_pos.y * in_pos.y * i_b.x * 0.012;
    w.x += sin(tempo * 1.7 + i_a.x * 0.13 + in_pos.x * 9.0) * vento;
    w.z += cos(tempo * 1.3 + i_a.z * 0.11 + in_pos.z * 9.0) * vento;
    gl_Position = mvp * vec4(w, 1.0);
    v_pos = w;
    v_nor = R * in_nor;
    v_uv = in_uv;
    v_strato = int(in_strato + 0.5);
    v_ao = in_ao;
    v_tinta = i_b.z;
}
"""

# Le foglie: la luce le attraversa quando il sole sta dietro.
FS_PIANTA = """#version 330
in vec3 v_pos;
in vec3 v_nor;
in vec2 v_uv;
flat in int v_strato;
in float v_ao;
flat in float v_tinta;
out vec4 frag;
uniform sampler2DArray foglie;
@LUCE@
void main() {
    vec4 t = texture(foglie, vec3(v_uv, float(v_strato)));
    vec2 dx = dFdx(v_uv) * 512.0, dy = dFdy(v_uv) * 512.0;
    float l = max(0.0, 0.5 * log2(max(dot(dx, dx), dot(dy, dy))));
    if (v_strato < 3 && t.a * (1.0 + l * 0.22) < 0.5) discard;
    vec3 N = normalize(v_nor), V = normalize(eye - v_pos);
    // un cartoncino visto di taglio e' una scheggia: si sfarina finche' sparisce
    vec3 piatto = cross(dFdx(v_pos), dFdy(v_pos));
    float taglio = abs(dot(normalize(piatto + 1e-9), V));
    float grana = fract(52.98 * fract(dot(gl_FragCoord.xy, vec2(0.0671, 0.00584))));
    if (v_strato < 3 && taglio < 0.18 + 0.22 * grana) discard;
    float dist = length(eye - v_pos);
    vec3 a = lin(t.rgb);
#ifdef LEGGERA
    // in fondo le chiome si fanno ombra da sole, senza andarla a cercare
    float om = dist < 260.0 ? ombra(v_pos, N) : 0.8;
#else
    float om = ombra(v_pos, N);
#endif
    vec3 c;
    if (v_strato == 3) c = luce(v_pos, a, N, V, 0.9, 0.0, v_ao * 0.7, 0.03, om);
    else {
        a *= mix(vec3(0.44, 0.52, 0.46), vec3(0.86, 0.80, 0.56), v_tinta)
             * (v_strato == 2 ? vec3(0.62, 0.72, 0.62) : vec3(0.95, 0.92, 0.80));
        float nl = dot(N, sun);
        float dif = max(nl * 0.75 + 0.25, 0.0);
        float tra = pow(max(dot(-V, sun), 0.0), 3.0) * 0.8 + 0.08;
        c = a * texture(irr_tex, eq(N)).rgb * v_ao * 1.05
            + a * sun_col * om * (dif * v_ao + tra * vec3(1.15, 1.2, 0.45) * v_ao);
        c += sun_col * om * ggx(N, V, sun, 0.5) * 0.025 * v_ao;
        c += a * torri(v_pos) * v_ao;
    }
    frag = vec4(aria(c, v_pos), dist);
}
"""

# L'ombra delle foglie, bucata come loro.
FS_PIANTA_OMBRA = """#version 330
in vec2 v_uv;
flat in int v_strato;
uniform sampler2DArray foglie;
void main() {
    if (v_strato < 3 && textureLod(foglie, vec3(v_uv, float(v_strato)), 2.0).a < 0.42) discard;
}
"""

# Il pubblico: un cartoncino a persona.
VS_GENTE = """#version 330
uniform mat4 mvp;
in vec2 in_q;
in vec3 i_pos;
in vec2 i_dir;
in vec2 i_caso;
in float i_g;
uniform float lontano;
in vec3 i_col;
uniform vec3 eye;
out vec3 v_pos;
out vec2 v_q;
flat out vec2 v_caso;
flat out vec3 v_col;
out vec3 v_nor;
void main() {
    vec3 r = normalize(vec3(-i_dir.y, 0.0, i_dir.x));
    float su = i_caso.x > 0.80 ? 0.42 : 0.0;
    vec3 w = i_pos + r * (in_q.x * 0.42 + (i_caso.y - 0.5) * 0.12)
             + vec3(0.0, (in_q.y * 0.5 + 0.5) * (1.12 + su), 0.0);
    gl_Position = mvp * vec4(w, 1.0);
    // oltre qualche centinaio di metri uno spettatore e' meno di un pixel
    if (distance(eye, i_pos) > lontano) gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
    v_pos = w;
    v_q = vec2(in_q.x * 0.42, (in_q.y * 0.5 + 0.5) * (1.12 + su) - su);
    v_caso = i_caso;
    v_col = i_col;
    v_nor = normalize(vec3(i_dir.x, 0.5, i_dir.y));
}
"""

# Testa, maglia, braccia alzate; i posti vuoti sono sedili.
FS_GENTE = """#version 330
in vec3 v_pos;
in vec2 v_q;
flat in vec2 v_caso;
flat in vec3 v_col;
in vec3 v_nor;
out vec4 frag;
@LUCE@
float h1(float x) { return fract(sin(x * 91.17) * 43758.54); }
void main() {
    vec2 q = v_q;
    float k = v_caso.y;
    vec3 a;
    float in_ = 0.0;
    if (v_caso.x < 0.0) {
        if (abs(q.x) > 0.22 || q.y > 0.55) discard;
        a = lin(v_col);
    } else {
        q.x += (h1(k * 3.0) - 0.5) * 0.08;
        float h = 0.92 + 0.10 * h1(k * 7.0);
        float te = length((q - vec2(0.0, h)) / vec2(0.095, 0.125));
        vec2 b = abs(q - vec2(0.0, 0.50)) - vec2(0.14, 0.18);
        float co = length(max(b, 0.0)) - 0.09;
        float br = 1e3;
        if (h1(k * 11.0) > 0.80) {
            vec2 z = q - vec2(sign(q.x) * 0.24, 0.9);
            br = max(abs(z.x) - 0.045, abs(z.y) - 0.26);
        }
        vec3 maglia
            = h1(k * 5.0) < 0.42
                  ? vec3(0.50, 0.015, 0.02)
                  : (h1(k * 5.0) < 0.55
                         ? vec3(0.62)
                         : (h1(k * 5.0) < 0.66
                                ? vec3(0.62, 0.20, 0.01)
                                : (h1(k * 5.0) < 0.78
                                       ? vec3(0.02, 0.03, 0.10)
                                       : vec3(h1(k * 13.0), h1(k * 17.0), h1(k * 19.0)) * 0.45)));
        vec3 pelle
            = mix(vec3(0.50, 0.27, 0.17), vec3(0.16, 0.075, 0.04), h1(k * 23.0) * h1(k * 29.0));
        if (te < 1.0) {
            a = pelle;
            if (q.y > h + 0.03) a = h1(k * 31.0) > 0.45 ? maglia * 0.9 : vec3(0.03, 0.02, 0.015);
        } else if (co < 0.0)
            a = maglia;
        else if (br < 0.0)
            a = pelle;
        else if (q.y < 0.28 && abs(q.x) < 0.17)
            a = vec3(0.03, 0.04, 0.08);
        else
            discard;
        a = mix(vec3(dot(a, vec3(0.33))), a, 0.82) * 0.85;
        a *= 0.6 + 0.4 * smoothstep(0.1, 0.9, q.y);
    }
    vec3 N = normalize(v_nor + vec3(q.x * 1.5, 0.0, q.x * 1.5));
    float om = ombra(v_pos + v_nor * 0.2, N);
    vec3 c = a
             * (texture(irr_tex, eq(N)).rgb * 0.62 + sun_col * max(dot(N, sun) * .8 + .2, 0.0) * om
                + torri(v_pos) * 0.8);
    frag = vec4(aria(c, v_pos), length(eye - v_pos));
}
"""

# I ciuffi d'erba attorno al punto che si guarda.
VS_ERBA = """#version 330
uniform mat4 mvp;
uniform vec3 centro;
uniform float raggio;
in vec3 in_pos;
in vec3 in_nor;
in vec4 i_a;
in vec4 i_b;
out vec3 v_pos;
out vec3 v_nor;
out float v_h;
flat out float v_t;
void main() {
    float c = cos(i_b.x), s = sin(i_b.x);
    vec3 q = vec3(in_pos.x * c - in_pos.z * s, in_pos.y, in_pos.x * s + in_pos.z * c);
    float d = length(i_a.xyz - centro);
    float k = i_a.w * (1.0 - smoothstep(raggio * 0.55, raggio, d));
    vec3 w = i_a.xyz + q * vec3(1.0, k, 1.0) * vec3(1.0 + d * 0.012, 1.0, 1.0 + d * 0.012);
    gl_Position = mvp * vec4(w, 1.0);
    v_pos = w;
    v_h = in_pos.y / 0.1;
    v_t = i_b.y;
    v_nor = vec3(0.0, 1.0, 0.0)
            + vec3(in_nor.x * c - in_nor.z * s, 0.0, in_nor.x * s + in_nor.z * c) * 0.45;
}
"""

# I fili d'erba.
FS_ERBA = """#version 330
in vec3 v_pos;
in vec3 v_nor;
in float v_h;
flat in float v_t;
out vec4 frag;
uniform float secco;
@LUCE@
void main() {
    vec3 V = normalize(eye - v_pos);
    vec3 N = normalize(v_nor);
    vec3 a = mix(vec3(0.055, 0.105, 0.018), vec3(0.15, 0.20, 0.05), v_t);
    a = mix(a, vec3(0.30, 0.26, 0.11), step(0.86, fract(v_t * 7.3)) * secco);
    float om = ombra(v_pos, vec3(0, 1, 0));
    float h = clamp(v_h, 0.0, 1.0);
    float ao = 0.35 + 0.65 * h;
    float tra = pow(max(dot(-V, sun), 0.0), 4.0) * 0.8;
    vec3 c = a * ao
             * (texture(irr_tex, eq(N)).rgb + sun_col * om * (max(dot(N, sun), 0.0) * 0.9 + tra)
                + torri(v_pos));
    c += sun_col * om * ggx(N, V, sun, 0.45) * 0.02 * h;
    frag = vec4(aria(c * (1.0 - 0.25 * bagnato), v_pos), length(eye - v_pos));
}
"""

# Le monoposto: vernice con il trasparente sopra, carbonio, gomma.
FS_AUTO = """#version 330
in vec3 v_pos;
in vec3 v_nor;
in vec3 v_loc;
flat in int v_parte;
in vec3 v_nloc;
in vec3 v_col;
in vec3 v_col2;
flat in int v_stile;
in vec3 v_gomma;
flat in int v_livrea;
out vec4 frag;
uniform sampler2DArray livree;
@LUCE@
@RUMORI@
@LIVREA@
void main() {
    vec3 N = normalize(v_nor), V = normalize(eye - v_pos);
    if (dot(N, V) < 0.0) N = -N;
    float l_;
    vec3 a = lin(livrea(l_));
    vec3 p = v_loc;
    vec3 em = vec3(0.0);
    float r = 0.35, met = 0.0, F = 0.04, lacca = 1.0;
    float ao = 0.35 + 0.65 * smoothstep(-0.05, 0.55, p.y);
    if (N.y < -0.3) ao *= 0.5;
    if (v_parte == 2 || v_parte == 6) {  // carbonio a trama
        vec2 q = (abs(v_nloc.y) > 0.6 ? p.xz : p.xy) * 90.0;
        float t = mod(floor(q.x) + floor(q.y), 2.0);
        float vi = 1.0 - smoothstep(3.0, 10.0, length(eye - v_pos));
        a = vec3(0.013) * (1.0 + 0.7 * (t - 0.5) * vi);
        r = 0.32;
        // il fondo e' opaco di polvere e gomma: non specchia come una pancia
        lacca = p.y < 0.13 ? 0.15 : 0.7;
    } else if (v_parte == 3) {
        float rr = length(vec2(p.x - sign(p.x) * ruote.x, p.y - ruote.y)) / ruote.y;
        lacca = 0.0;
        r = 0.72;
        if (a.r + a.g < 0.05) {
            a = vec3(0.012)
                * (0.8
                   + 0.6 * rum(vec2(atan(p.y - ruote.y, p.x - sign(p.x) * ruote.x) * 30.0, p.z * 20.0)));
            if (abs(p.z) < 0.99 && rr > 0.96) r = 0.55;
        }
    } else if (v_parte == 4) {
        a = vec3(0.05);
        met = 0.8;
        r = 0.3;
        lacca = 0.0;
    } else if (v_parte == 5) {
        r = 0.2;
    } else {
        a = pow(a, vec3(1.12)) * 0.9;
        r = 0.42;
    }
    float om = ombra(v_pos, N);
    vec3 c = luce(v_pos, a, N, V, r, met, ao, v_parte < 2 ? 0.006 : F, om);
    if (lacca > 0.0) {  // il trasparente sopra alla vernice: specchio di taglio
        float nv = max(dot(N, V), 0.0);
        float fr = 0.035 + 0.75 * pow(1.0 - nv, 5.0);
        fr *= lacca;
        vec3 R = reflect(-V, N);
        vec3 h = cielo(vec3(R.x, abs(R.y) * 0.97 + 0.03, R.z), 1.5);
        vec3 sotto
            = vec3(0.05) * (texture(irr_tex, vec2(0.5, 0.05)).rgb + sun_col * 0.5 + torri(v_pos));
        h = mix(sotto, h, smoothstep(-0.12, 0.10, R.y));
        if (notte > 0.5) {
            float b = smoothstep(0.93, 0.97, sin(R.x * 9.0 + R.z * 7.0))
                      * smoothstep(0.1, 0.35, R.y) * (1.0 - smoothstep(0.6, 0.9, R.y));
            h += b * vec3(1.0, 0.96, 0.9) * 5.0 * torri(v_pos);
        }
        c = c * (1.0 - fr) + h * fr * ao + sun_col * om * ggx(N, V, sun, 0.10) * 0.05 * lacca;
    }
    if (p.x < -2.35 && abs(p.z) < 0.07 && p.y > 0.20 && p.y < 0.52)
        em = vec3(9.0, 0.25, 0.12) * max(bagnato, notte * 0.35);
    c += em;
    float dist = length(eye - v_pos);
    frag = vec4(min(aria(c, v_pos), vec3(40.0)), dist);
}
"""

# Il cielo e le colline all'orizzonte.
FS_CIELO = """#version 330
in vec2 v_ndc;
in vec2 v_uv;
out vec4 frag;
uniform mat4 inv_vp;
uniform float colline;
uniform float bosco;
@LUCE@
@RUMORI@
void main() {
    vec4 q = inv_vp * vec4(v_ndc, 1.0, 1.0);
    vec3 d = normalize(q.xyz / q.w - eye);
    vec2 uv = eq(vec3(d.x, max(d.y, 0.0), d.z));
    if (notte < 0.5) {
        vec2 w = vec2(fbm(uv * vec2(900.0, 450.0)), fbm(uv * vec2(900.0, 450.0) + 40.0)) - 0.5;
        uv += w * vec2(0.0011, 0.0016) * smoothstep(0.0, 0.1, d.y);
    }
    vec3 c = textureLod(cielo_tex, uv, 0.0).rgb;
    float s = max(dot(d, sun), 0.0);
    c += sun_col * (pow(s, 2500.0) * 6.0 + pow(s, 120.0) * 0.25 + pow(s, 14.0) * 0.09);
    // catene lontane: tre crinali, ognuno piu' azzurro
    float az = atan(d.x, -d.z);
    vec3 or_ = cielo(normalize(vec3(d.x, 0.03, d.z)), 5.0);
    for (int i = 2; i >= 0; i--) {
        float k = float(i);
        float h = colline * (0.035 + 0.022 * k)
                  * (0.35 + 0.9 * fbm(vec2(az * (5.0 + 4.0 * k) + k * 13.0, k))
                     + bosco * 0.035 * fbm(vec2(az * 260.0, k)));
        float al = smoothstep(h + 0.0012, h - 0.0012, d.y);
        vec3 cc
            = mix(vec3(0.035, 0.055, 0.03) * (texture(irr_tex, vec2(.5, .3)).rgb + sun_col * .5),
                  or_, 0.50 + 0.17 * k);
        if (notte > 0.5) cc = or_ * 0.4;
        // in fondo alle valli l'aria e' piu' spessa: il piede dei monti si
        // perde nella foschia, e non si vede dove finisce il terreno
        cc = mix(cc, or_, exp(-max(d.y, 0.0) * 70.0));
        c = mix(c, cc, al);
    }
    frag = vec4(min(c, vec3(60.0)), 30000.0);
}
"""

# L'acqua alzata dalle macchine.
VS_FUMO = """#version 330
uniform mat4 mvp;
uniform vec3 destra;
uniform vec3 su;
in vec2 in_q;
in vec4 i_a;
in vec4 i_b;
out vec2 v_q;
out vec3 v_pos;
flat out vec4 v_b;
void main() {
    vec3 w = i_a.xyz + (destra * in_q.x * 1.25 + su * in_q.y) * i_a.w;
    gl_Position = mvp * vec4(w, 1.0);
    v_q = in_q;
    v_pos = w;
    v_b = i_b;
}
"""

# Una nuvola d'acqua.
FS_FUMO = """#version 330
in vec2 v_q;
in vec3 v_pos;
flat in vec4 v_b;
out vec4 frag;
@LUCE@
@RUMORI@
void main() {
    float d = length(v_q);
    float n = fbm(v_q * 1.8 + v_b.xy * 37.0);
    float a = smoothstep(1.0, 0.1, d + (n - 0.5) * 0.9) * v_b.z;
    a *= smoothstep(0.0, 0.5, v_pos.y - v_b.w + 0.05);
    vec3 c = texture(irr_tex, vec2(0.5, 0.15)).rgb * 0.72 + sun_col * 0.2 + torri(v_pos) * 0.5;
    frag = vec4(aria(c, v_pos), a);
}
"""

# Il buio sotto alla macchina.
FS_MACCHIA = """#version 330
in vec2 v_q;
out vec4 frag;
void main() {
    vec2 q = abs(v_q);
    float d = max(smoothstep(0.72, 1.0, q.x), smoothstep(0.55, 1.0, q.y));
    frag = vec4(0.0, 0.0, 0.0, 0.62 * (1.0 - d));
}
"""

# L'occlusione ambientale: il buio negli angoli, dalla sola profondita'.
FS_AO = """#version 330
in vec2 v_uv;
in vec2 v_ndc;
out vec4 frag;
uniform sampler2D scena;
uniform mat4 inv_vp;
uniform mat4 vp;
uniform vec3 eye;
vec3 dir(vec2 uv) {
    vec4 q = inv_vp * vec4(uv * 2.0 - 1.0, 1.0, 1.0);
    return normalize(q.xyz / q.w - eye);
}
vec3 pos(vec2 uv) { return eye + dir(uv) * abs(texture(scena, uv).a); }
void main() {
    float D = abs(texture(scena, v_uv).a);
    if (D > 400.0) {
        frag = vec4(1.0);
        return;
    }
    vec2 t = 1.5 / vec2(textureSize(scena, 0));
    vec3 P = pos(v_uv);
    vec3 dx1 = pos(v_uv + vec2(t.x, 0)) - P, dx2 = P - pos(v_uv - vec2(t.x, 0)),
         dy1 = pos(v_uv + vec2(0, t.y)) - P, dy2 = P - pos(v_uv - vec2(0, t.y));
    vec3 dx = dot(dx1, dx1) < dot(dx2, dx2) ? dx1 : dx2,
         dy = dot(dy1, dy1) < dot(dy2, dy2) ? dy1 : dy2;
    vec3 N = normalize(cross(dx, dy));
    if (dot(N, eye - P) < 0.0) N = -N;
    float R = clamp(D * 0.045, 0.35, 5.0);
    float o = 0.0;
    float a0 = fract(sin(dot(gl_FragCoord.xy, vec2(12.98, 78.23))) * 43758.5) * 6.28;
    vec3 T = normalize(abs(N.y) < 0.9 ? cross(N, vec3(0, 1, 0)) : cross(N, vec3(1, 0, 0))),
         B = cross(N, T);
    for (int i = 0; i < 20; i++) {
        float k = (float(i) + 0.5) / 20.0;
        float a = a0 + float(i) * 2.4;
        float z = sqrt(1.0 - k);
        vec3 s = (T * cos(a) + B * sin(a)) * sqrt(k) + N * (z * 0.9 + 0.1);
        vec3 Q = P + s * R * (0.15 + 0.85 * fract(k * 7.31));
        vec4 c = vp * vec4(Q, 1.0);
        vec2 uv = c.xy / c.w * 0.5 + 0.5;
        float dq = length(Q - eye), ds = abs(texture(scena, uv).a);
        float dif = dq - ds;
        if (dif > R * 0.03 && dif < R * 1.5) o += 1.0;
    }
    float v = 1.0 - o / 20.0;
    frag = vec4(vec3(mix(v, 1.0, smoothstep(250.0, 400.0, D))), 1.0);
}
"""

# Le luci forti, da cui nasce l'alone.
FS_ALONE = """#version 330
in vec2 v_uv;
out vec4 frag;
uniform sampler2D scena;
void main() {
    vec3 s = vec3(0.0);
    vec2 t = 2.0 / vec2(textureSize(scena, 0));
    for (int i = -1; i <= 1; i++)
        for (int j = -1; j <= 1; j++) {
            vec3 c = min(texture(scena, v_uv + vec2(i, j) * t).rgb, vec3(24.0));
            float l = max(max(c.r, c.g), c.b);
            s += c * max(l - 1.1, 0.0) / max(l, 1e-3);
        }
    frag = vec4(s / 9.0, 1.0);
}
"""

# Una sfocatura in una direzione.
FS_SFOCA = """#version 330
in vec2 v_uv;
out vec4 frag;
uniform sampler2D tex;
uniform vec2 passo;
void main() {
    vec3 c = vec3(0.0);
    float w = 0.0;
#ifdef LEGGERA
    for (int i = -12; i <= 12; i += 2) {
#else
    for (int i = -12; i <= 12; i++) {
#endif
        float k = exp(-float(i * i) / 55.0);
        c += texture(tex, v_uv + passo * float(i)).rgb * k;
        w += k;
    }
    frag = vec4(c / w, 1.0);
}
"""

# La passata finale: occlusione, riflessi sul bagnato, fuoco, alone, pioggia, colori.
FS_FINE = """#version 330
in vec2 v_uv;
in vec2 v_ndc;
out vec4 frag;
uniform sampler2D scena;
uniform sampler2D ao;
uniform sampler2D b1;
uniform sampler2D b2;
uniform mat4 inv_vp;
uniform mat4 vp;
uniform vec2 misura;
uniform float espo;
uniform float pioggia;
uniform vec3 tono;
uniform sampler2D morbida;
uniform vec2 fuoco;
uniform float fuoco_d;
uniform float tilt;
uniform float replay;
uniform float tempo;
uniform float con_ao;
uniform float con_riflessi;
uniform mat4 vp_prima;
uniform float mosso;
uniform vec4 vicine[8];
@LUCE@
@RUMORI@
vec3 dir(vec2 uv) {
    vec4 q = inv_vp * vec4(uv * 2.0 - 1.0, 1.0, 1.0);
    return normalize(q.xyz / q.w - eye);
}
// questo punto sta su una delle macchine piu' vicine?
bool macchina(vec3 p, int quante) {
    for (int k = 0; k < quante; k++) {
        vec3 q = p - vicine[k].xyz;
        float ca = cos(vicine[k].w), sa = sin(vicine[k].w);
        vec2 l = vec2(q.x * ca + q.z * sa, q.z * ca - q.x * sa);
        if (abs(l.x) < 3.1 && abs(l.y) < 1.05 && q.y > 0.025 && q.y < 1.2) return true;
    }
    return false;
}
vec3 aces(vec3 x) {
    const mat3 A
        = mat3(0.59719, 0.07600, 0.02840, 0.35458, 0.90834, 0.13383, 0.04823, 0.01566, 0.83777);
    const mat3 B = mat3(1.60475, -0.10208, -0.00327, -0.53108, 1.10813, -0.07276, -0.07367,
                        -0.00605, 1.07602);
    x *= 1.05;
    x = A * x;
    x = (x * (x + 0.0245786) - 0.000090537) / (x * (0.983729 * x + 0.4329510) + 0.238081);
    return clamp(B * x, 0.0, 1.0);
}
float aof(vec2 uv, float D) {
    float s = 0.0, w = 0.0;
    vec2 t = 1.0 / vec2(textureSize(ao, 0));
    for (int i = -2; i <= 2; i++)
        for (int j = -2; j <= 2; j++) {
            vec2 u = uv + vec2(i, j) * t;
            float d = abs(texture(scena, u).a);
            float k = exp(-abs(d - D) / (0.02 * D + 0.05));
            s += texture(ao, u).r * k;
            w += k;
        }
    return s / max(w, 1e-3);
}
void main() {
#ifdef LEGGERA
    vec2 t = 0.25 / vec2(textureSize(scena, 0));     // qui la tela sfuma gia' da sola
#else
    vec2 t = 0.5 / vec2(textureSize(scena, 0));
#endif
    vec3 c = vec3(0.0);
    float w = 0.0;
    for (int i = -1; i <= 1; i += 2)
        for (int j = -1; j <= 1; j += 2) {
            vec3 s = texture(scena, v_uv + vec2(i, j) * t).rgb;
            float k = 1.0 / (1.0 + max(max(s.r, s.g), s.b));
            c += s * k;
            w += k;
        }
    c /= w;
    float da = texture(scena, v_uv).a;
    float D = abs(da);
    if (con_ao > 0.5) c *= mix(1.0, pow(aof(v_uv, D), 1.5), 0.85);
    vec3 d = dir(v_uv);
    vec3 P = eye + d * D;
#ifndef LEGGERA
    if (con_riflessi > 0.5 && da < 0.0
        && bagnato > 0.05) {  // l'acqua sull'asfalto: si cerca nello schermo quello che si riflette
        float poz = smoothstep(0.40, 0.62, fbm(P.xz / 5.5) * 0.7 + fbm(P.xz / 1.3) * 0.3);
        vec3 som = vec3(0.0);
        float fr = 0.03 + 0.97 * pow(1.0 - max(-d.y, 0.0), 5.0);
        float ju = fract(52.98 * fract(dot(gl_FragCoord.xy, vec2(0.0671, 0.00584))));
        for (int g = 0; g < int(con_riflessi + 0.5); g++) {
            vec2 e = vec2(h21(gl_FragCoord.xy + float(g) * 7.0),
                          h21(gl_FragCoord.yx + float(g) * 13.0))
                     - 0.5;
            vec3 N = normalize(vec3(e.x * 0.5, 9.0 + 26.0 * poz, e.y * 2.0));
            vec3 R = reflect(d, N);
            R.y = abs(R.y);
            vec3 ref = cielo(R, 3.0);
            float L = 0.25 + 0.3 * ju;
            bool ok = false;
            for (int i = 0; i < 44; i++) {
                vec3 Q = P + R * L;
                vec4 q = vp * vec4(Q, 1.0);
                if (q.w < 0.1) break;
                vec2 uv = q.xy / q.w * 0.5 + 0.5;
                if (any(lessThan(uv, vec2(0.0))) || any(greaterThan(uv, vec2(1.0)))) break;
                float ds = texture(scena, uv).a, dq = length(Q - eye);
                if (ds > 0.0 && dq > ds + 0.02 && dq < ds + 1.0 + L * 0.25) {
                    ref = min(texture(scena, uv).rgb, vec3(7.0));
                    break;
                }
                L *= 1.14;
                L += 0.08;
            }
            som += ref;
        }
        som /= max(floor(con_riflessi + 0.5), 1.0);
        c = mix(c, som,
                clamp(fr * (0.45 + 0.75 * poz) + 0.05 * poz, 0.0, 0.92) * bagnato
                    * (1.0 - smoothstep(150.0, 400.0, D) * 0.4));
    }
#endif
    // fuori fuoco: quello che sta lontano dal soggetto, col teleobiettivo; e il plastico dall'alto
    float coc = fuoco.x * smoothstep(0.18, 1.6, abs(D - fuoco_d) / max(fuoco_d, 1.0));
    coc = max(coc, max(smoothstep(0.30, 0.0, v_uv.y), smoothstep(0.86, 1.0, v_uv.y) * 0.6) * tilt);
    c = mix(c, texture(morbida, v_uv).rgb, coc);
#ifndef LEGGERA
    // il mosso: si guarda dov'era questo punto un fotogramma fa, e si striscia
    if (mosso > 0.5) {
        bool ferma = macchina(P, 8);
        vec4 qp = vp_prima * vec4(P, 1.0);
        vec2 s = v_uv - (qp.xy / max(qp.w, 0.01) * 0.5 + 0.5);
        s *= 0.5 * min(1.0, 0.05 / max(length(s), 1e-5));
        if (!ferma && qp.w > 0.1 && length(s * misura) > 1.0) {
            float g = h21(gl_FragCoord.xy + 3.0) - 0.5;
            vec3 som = c;
            float n = 1.0;
            for (int k = 0; k < int(mosso + 0.5); k++) {
                vec2 u = v_uv + s * ((float(k) + 0.5 + g) / mosso - 0.5);
                float ds = abs(texture(scena, u).a);
                // quello che sta davanti - le macchine - non sbava sullo sfondo
                float k1 = step(D * 0.86 - 0.3, ds);
                if (k1 > 0.5 && ds < 90.0 && macchina(eye + dir(u) * ds, 3)) k1 = 0.0;
                som += min(texture(scena, u).rgb, vec3(8.0)) * k1;
                n += k1;
            }
            c = som / n;
        }
    }
#endif
    c += texture(b1, v_uv).rgb * 0.10 + texture(b2, v_uv).rgb * 0.13;
    if (pioggia > 0.0) {
        for (int k = 0; k < 3; k++) {
            float z = 1.0 + float(k) * 0.8;
            vec2 q
                = vec2(v_uv.x * misura.x / misura.y + v_uv.y * 0.12, v_uv.y) * vec2(95.0, 4.5) * z
                  + float(k) * 19.0;
            float cc = h21(vec2(floor(q.x), 3.0 + float(k)));
            q.y += cc * 17.0 - tempo * (9.0 + 4.0 * cc);
            float h = h21(floor(q));
            float l = smoothstep(0.32, 0.0, abs(fract(q.x) - 0.5))
                      * smoothstep(0.0, 0.5, fract(q.y)) * smoothstep(1.0, 0.7, fract(q.y))
                      * step(0.72, h);
            c += vec3(0.55, 0.6, 0.65) * l * 0.045 * pioggia;
        }
    }
    c *= espo * tono;
    vec2 u = v_uv - 0.5;
    c *= 1.0 - 0.45 * dot(u, u);
    c = aces(c);
    c = pow(c, vec3(1.0 / 2.2));
    float g = dot(c, vec3(0.299, 0.587, 0.114));
    c = mix(vec3(g), c, 1.06);
    c = mix(c, vec3(g) * vec3(0.93, 0.99, 1.08), replay * 0.22);
    c += (h21(gl_FragCoord.xy + fract(tempo) * 50.0) - 0.5) * 0.010;
    frag = vec4(clamp(c, 0.0, 1.0), 1.0);
}
"""

# I bordi ammorbiditi (FXAA) dove la scena non si disegna piu' grande del vero.
FS_BORDI = """#version 330
in vec2 v_uv;
out vec4 frag;
uniform sampler2D tex;
float lu(vec2 u) { return dot(texture(tex, u).rgb, vec3(0.299, 0.587, 0.114)); }
void main() {
    vec2 t = 1.0 / vec2(textureSize(tex, 0));
    vec3 c = texture(tex, v_uv).rgb;
    float m = lu(v_uv), a = lu(v_uv + vec2(-1, -1) * t), b = lu(v_uv + vec2(1, -1) * t),
          d = lu(v_uv + vec2(-1, 1) * t), e = lu(v_uv + vec2(1, 1) * t);
    float mi = min(m, min(min(a, b), min(d, e))), ma = max(m, max(max(a, b), max(d, e)));
    if (ma - mi < max(0.03, ma * 0.10)) {
        frag = vec4(c, 1.0);
        return;
    }
    vec2 v = vec2(-((a + b) - (d + e)), (a + d) - (b + e));
    float r = max((a + b + d + e) * 0.03125, 0.0078);
    v = clamp(v / (min(abs(v.x), abs(v.y)) + r), -8.0, 8.0) * t;
    vec3 x = 0.5 * (texture(tex, v_uv - v / 6.0).rgb + texture(tex, v_uv + v / 6.0).rgb);
    vec3 y = x * 0.5 + 0.25 * (texture(tex, v_uv - v * 0.5).rgb + texture(tex, v_uv + v * 0.5).rgb);
    float l = dot(y, vec3(0.299, 0.587, 0.114));
    frag = vec4(l < mi || l > ma ? x : y, 1.0);
}
"""


def _monta() -> None:
    """Incolla i pezzi comuni negli shader che li chiamano."""
    comuni = {"LUCE": LUCE, "RUMORI": RUMORI, "CAMPI": CAMPI, "LIVREA": LIVREA}
    g = globals()
    for nome in [n for n in g if n.startswith(("VS_", "FS_"))]:
        testo = g[nome]
        for k, v in comuni.items():
            testo = testo.replace(f"@{k}@", v)
        g[nome] = testo


_monta()


def leggera(testo: str) -> str:
    """Lo stesso shader, per le schede integrate."""
    return testo.replace("#version 330\n", "#version 330\n#define LEGGERA\n", 1)


def rumori(lato: int = 1024, celle: int = 64) -> bytes:
    """La tela dei rumori per la versione leggera: `lato` punti per `celle` caselle,
    e si ripete senza giunte. Tre canali: rumore semplice, quattro ottave, niente."""
    import numpy as np
    caso = np.random.default_rng(11)

    def rumore(n):
        q = caso.random((n, n))
        x = np.arange(lato) * n / lato
        i, f = np.floor(x).astype(int), x % 1.0
        f = f * f * (3.0 - 2.0 * f)
        j = (i + 1) % n
        righe = q[:, i] * (1 - f) + q[:, j] * f
        return righe[i] * (1 - f)[:, None] + righe[j] * f[:, None]
    uno = rumore(celle)
    piu = sum(rumore(celle * 2 ** k) * 0.5 ** (k + 1) for k in range(4))
    tela = np.stack([uno, piu, uno * 0], axis=2)
    return (tela * 255.0 + 0.5).astype(np.uint8).tobytes()
