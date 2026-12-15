/* Tidewatch, level 3: 3D. The scene behind the header and the depth of the passage cards.
   three.js and the scene load only when the header is near and the browser has a quiet moment
   (lazyScene); a browser without WebGL never downloads them and keeps the poster. The kit's stage
   reads the pointer itself, so the knoll follows it without a listener here. */
import { lazyScene, motionToggle } from "../../vendor/scenes/lazy.js";
import { mount as mountDepth } from "../../vendor/scenes/depth.js";

const box = document.getElementById("hero-scene");
const hero = document.querySelector(".hero");

const chart = box && lazyScene(box, () => import("../../vendor/scenes/contour.js"), {
  calm: "left",        // the text sits on the left: the chart thins out there
  levels: 14,
  indexStrength: 0.6,  // quiet index lines
  tint: 0.5,
  marks: false,        // no soundings: this chart is a mood, not data
  grid: false,
  speed: 0.6,
  view: "tilt",        // the sea floor as a sheet of land in perspective: real 3D relief
  angle: 38,
  height: 0.8,
  lazy: { timeout: 400 },
});

// As the header scrolls away the chart gets its progress (the kit eases the land back).
if (chart && hero) {
  chart.ready.then((scene) => {
    if (scene && scene.stage) scene.stage.onFrame(() => scene.setProgress(scene.stage.progressOf(hero)));
  });
}

mountDepth(document.querySelector(".passages"), { tilt: 7 });
motionToggle(document.getElementById("motion"));
