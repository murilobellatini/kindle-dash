/** The Munich skyline as SVG path data for a picture B pixels tall and 1920 wide, drawn on its bottom edge. */
function munichSkyline(B) {
  const box = (x, w, h) => `M${x} ${B}v${-h}h${w}v${h}z`;
  const gable = (x, w, h, r) => `M${x} ${B}v${-h}l${w / 2} ${-r}l${w / 2} ${r}v${h}z`;
  // Frauenkirche: two brick towers with their onion-shaped green domes, and the long roof
  const frau = x => box(x, 34, 82) + `M${x - 2} ${B - 80}c-3-16 7-19 12-26c3-4 5-6 6-11h2c1 5 3 7 6 11c5 7 15 10 12 26z` + box(x + 16, 2, 122);
  // Alter Peter: square tower, lantern and thin tip
  const peter = x => box(x, 30, 70) + box(x - 4, 38, 6).replace(`M${x - 4} ${B}`, `M${x - 4} ${B - 70}`) + `M${x + 3} ${B - 76}h24l-4-16h-16zM${x + 9} ${B - 92}h12l-6-30z`;
  // Neues Rathaus: tall pointed tower with a row of gables
  const rathaus = x => [0, 26, 52, 118, 144, 170].map(d => gable(x + d, 26, 40, 22)).join("") + box(x + 80, 36, 84) + `M${x + 76} ${B - 84}h44l-22-46z` + [78, 114].map(d => `M${x + d} ${B - 84}h8l-4-18z`).join("");
  // Theatinerkirche: two slim towers and the round dome
  const theatiner = x => box(x, 18, 66) + box(x + 92, 18, 66) + [0, 92].map(d => `M${x + d} ${B - 66}c0-12 6-12 9-24c3 12 9 12 9 24z`).join("") + box(x + 30, 50, 46) + `M${x + 30} ${B - 46}c0-40 50-40 50 0z` + box(x + 53, 4, 90);
  // Olympiaturm: needle with its two round decks
  const olympia = x => `M${x - 6} ${B}l4-96h4l4 96z` + box(x - 1, 2, 156) + `M${x - 14} ${B - 96}h28l-5 9h-18zM${x - 9} ${B - 110}h18l-3 7h-12z`;
  // Siegestor: arch with three openings
  const siegestor = x => `M${x} ${B}v-58h120v58h-14v-24a10 10 0 0 0-20 0v24h-14v-30a12 12 0 0 0-24 0v30h-14v-24a10 10 0 0 0-20 0v24zM${x + 50} ${B - 58}h20l-4-14h-12z`;
  const houses = []; for (let x = 0, i = 0; x < 1920; x += 46, i++) houses.push(gable(x, 46, 18 + (i * 13) % 17, 8 + (i * 7) % 11));
  const city = houses.join("") + frau(96) + frau(160) + box(130, 30, 52) + peter(330) + rathaus(520) + theatiner(960) + siegestor(1300) + olympia(1800);
  const alps = `M0 ${B}V1016l120-30 90 18 130-44 110 40 90-20 150 34 120-46 100 36 160-30 120 24 140-44 110 34 130-22 140 30 110-26 90 16V${B}z`;
  return {city, alps};
}
