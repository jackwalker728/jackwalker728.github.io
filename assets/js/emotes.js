/* What bodies do with a feeling: twelve emotes, small idle habits and how others answer. Everything works on a Figure (people.js). */
const clamp = (v, a, b) => v < a ? a : v > b ? b : v, sin = Math.sin;
export const EMOTES = [["👋", "wave", "Wave"], ["😂", "laugh", "Laugh"], ["❤️", "love", "Love"], ["👍", "nice", "Thumbs up"], ["💃", "dance", "Dance"], ["❓", "huh", "Huh?"], ["🙏", "vanakkam", "Vanakkam"], ["👏", "clap", "Clap"], ["😎", "cool", "Cool"], ["😢", "cry", "Cry"], ["😡", "angry", "Angry"], ["😮", "shock", "Shock"]];
export const LONG = { dance: 4.2, clap: 2.6, cry: 3, vanakkam: 2.6 };
/* how somebody nearby answers: emotes of their own, or just a face (":name") */
export const ANSWER = { wave: ["wave"], laugh: ["laugh", "laugh", ":happy"], love: ["love", ":shy", ":shy"], nice: ["nice", ":happy", "clap"], dance: ["dance", "dance", "clap"], huh: ["huh", ":think"], vanakkam: ["vanakkam"], clap: ["clap", ":wow"], cool: ["cool", "laugh", "nice"], cry: [":sad", ":sad", "huh"], angry: ["shock", ":sad", ":shock"], shock: ["shock", "huh", ":shock"] };
const HOLD = { wave: "happy", laugh: "laugh", love: "love", nice: "wink", dance: "wow", huh: "think", vanakkam: "calmly", clap: "happy", cool: "cool", cry: "cry", angry: "angry", shock: "shock", yawn: "yawn", chin: "think", look: "soft" };
/* f = Figure, age = seconds since the start, left = seconds until the end, t = clock. Call after the resting pose, before f.live().
   returns how high the body is (metres) and how far it has turned */
export function act(f, kind, age, left, t, seated = false) {
  const k = clamp(age * 6, 0, 1) * clamp(left * 4.5, 0, 1), H = f.head.rotation, out = { y: 0, yaw: 0 }, q = f.arms[1].position.length() ? -f.elbows[1].position.y / .207 : 1; let face = HOLD[kind];
  const both = fn => { for (const i of [0, 1]) fn(i, i ? 1 : -1); }, free = () => { f.noAuto = f.noAuto || [0, 0]; f.noAuto[0] = f.noAuto[1] = .1; }, aim = (i, x, y, z, F, N, g = .12) => { f.aim(i, x * q, y * q, z * q, k, F, N); f.gripV[i] = g; }, arm = (i, a, b, c, d = 0, g = .12) => { const A = f.arms[i].rotation, E = f.elbows[i].rotation, a0 = A.x, z0 = A.z, e0 = E.x, w0 = E.z; f.arm(i, a, b, c, d, g); A.x = a0 + (A.x - a0) * k; A.z = z0 + (A.z - z0) * k; E.x = e0 + (E.x - e0) * k; E.z = w0 + (E.z - w0) * k; };
  if (kind === "dance" || kind === "laugh") face = age % 2.1 > 1.5 && kind === "dance" ? "laugh" : face; if (kind === "angry" && age % 1.1 > .6) face = "shout"; if (face && left > .3) f.feel(face, .25);
  if (seated) { if (kind === "laugh") H.x -= (.16 + sin(t * 19) * .04) * k; else if (kind === "dance") H.z += sin(t * 9) * .2 * k; else if (kind === "vanakkam") H.x += .22 * k; else if (kind === "huh" || kind === "love") H.z += .2 * k; else if (kind === "cry") H.x += .2 * k; return out; }
  free(); const B = f.body.rotation;
  if (kind === "wave") { f.wave(1, t, k); H.z += .10 * k; H.x -= .04 * k; }
  else if (kind === "laugh") { const s = sin(t * 19); both(i => aim(i, .115, -.10, .195, [-1, -.1, .1], [0, 0, -1], .12)); B.x = (-.10 + s * .025) * k; H.x -= (.24 + s * .05) * k; H.z += sin(t * 3) * .08 * k; out.y = Math.abs(s) * .012 * k; }
  else if (kind === "love") { both(i => aim(i, .118, .045 + sin(t * 5) * .008, .27, [-.62, .78, .05], [0, .1, 1], .30)); f.thumb[0] = f.thumb[1] = .8; H.z += sin(t * 3.2) * .14 * k; B.z = sin(t * 3.2) * .035 * k; }
  else if (kind === "nice") { const p = clamp((age - .1) * 5, 0, 1), o = 1 + sin(p * Math.PI) * .10; aim(0, .13, .055 * o, .33 * o, [-.45, .05, .9], [-.9, 0, -.45], 1); f.thumb[0] = 1; H.z -= .12 * k; H.x -= .05 * k; }
  else if (kind === "dance") {
    const b = sin(t * 9), m = Math.floor(age / 1.05) % 4; f.walk(t * 9, .5, .3); B.x = 0; out.y = Math.abs(b) * .07 * k; if (m === 0) { arm(0, 2.3 + b * .4, .35, .5); arm(1, 2.3 - b * .4, .35, .5); } else if (m === 1) { arm(0, .3, 1.15 + b * .25, .2, 1.3 * Math.max(0, b)); arm(1, .3, 1.15 - b * .25, .2, 1.3 * Math.max(0, -b)); } else if (m === 2) { out.yaw = (age % 1.05) / 1.05 * Math.PI * 2; arm(0, .2, 1.5, .3); arm(1, .2, 1.5, .3); } else { const s = b > 0 ? 1 : 0; arm(s, 2.6, .5, .2, 0, .8); arm(1 - s, .3, .45, 1.6, .7, .3); } H.z += b * .14 * k;
  }
  else if (kind === "huh") { both(i => aim(i, .315, -.045, .17, [.75, .15, .65], [0, 1, -.1], .05)); H.z += .24 * k; H.x -= .04 * k; f.lift = .22 * k; }
  else if (kind === "vanakkam") { const bow = sin(clamp((age - .35) / 1.6, 0, 1) * Math.PI); both(i => aim(i, .034, .005, .215, [0, 1, .22], [-1, 0, 0], .0)); f.thumb[0] = f.thumb[1] = .9; H.x += (.10 + .26 * bow) * k; B.x = .15 * bow * k; }
  else if (kind === "clap") { const c = Math.abs(sin(t * 10)); both(i => aim(i, .026 + c * .10, .035, .24, [-.02 + c * .25, .72, .68], [-1, 0, 0], .03)); f.thumb[0] = f.thumb[1] = .8; H.z += sin(t * 5) * .06 * k; out.y = (1 - c) * .012 * k; }
  else if (kind === "cool") { aim(0, -.055, -.035, .195, [-1, .12, -.25], [-.1, -.1, -1], .25); aim(1, -.045, .010, .225, [-1, .22, -.25], [-.1, -.1, -1], .25); H.x += (-.07 + Math.max(0, sin(t * 4)) * .07) * k; H.z += .07 * k; B.x = -.04 * k; }
  else if (kind === "cry") { const s = sin(t * 13); both(i => aim(i, .115, .285 + s * .008, .295, [-.45, .85, -.15], [-.2, -.1, -1], .85)); H.x += (.16 + s * .025) * k; B.x = .10 * k; out.y = -.008 * k; }
  else if (kind === "angry") { const st = Math.max(0, sin(age * 9)); both(i => aim(i, .255, -.215 + sin(t * 30 + i) * .006, .13, [-.1, -.8, .6], [-1, 0, 0], 1)); f.thumb[0] = f.thumb[1] = .4; f.legs[0].rotation.x = -st * .70 * k; f.knees[0].rotation.x = st * 1.05 * k; H.x += .10 * k; H.y += sin(t * 22) * .06 * k; B.x = .09 * k; f.lift = .12 * k; }
  else if (kind === "shock") { both(i => aim(i, .185, .195, .185, [-.12, 1, -.02], [-1, 0, -.15], .03)); H.x -= .10 * k; B.x = -.09 * k; out.y = Math.max(0, sin(clamp(age * 5, 0, 1) * Math.PI)) * .10; }
  else if (kind === "yawn") { const u = sin(clamp(age / (age + left), 0, 1) * Math.PI); aim(1, .125, .225, .30, [-1, .35, .05], [0, 0, -1], .12); arm(0, 1.2 * u + .2, 1.5 * u, .5, 0, .5); H.x -= .16 * u; B.x = -.06 * u; }
  else if (kind === "chin") { aim(0, .055, .125, .265, [-.25, 1, -.1], [-.5, 0, -.85], .72); aim(1, -.045, -.035, .20, [-1, .1, -.2], [0, 0, -1], .25); H.z += .10 * k; H.x -= .05 * k; }
  else if (kind === "look") { H.y += sin(age / (age + left) * Math.PI * 2) * .75 * k; H.x -= .05 * k; }
  return out;
}
/* the feeling in a line of text, so faces fit the words */
export function toneOf(s) { return /😂|🤣|haha|joke|respawn/i.test(s) ? "laugh" : /❤|love|beautiful|thank/i.test(s) ? "love" : /sorry|sad|lost|died|😢|miss /i.test(s) ? "sad" : /\bbug|crash|deadline|broke/i.test(s) ? "grit" : /\?/.test(s) ? "think" : /wow|!.*!|🔥|🎉/i.test(s) ? "wow" : /!/.test(s) ? "happy" : "soft"; }
