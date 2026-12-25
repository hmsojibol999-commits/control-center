/* FX.surface: a real textured material in one line. Load: <script src="lib/fx-surface.js"></script>
   const wood = FX.surface(THREE, {color: 'assets/wood_diff.jpg', normal: 'assets/wood_nor.jpg', rough: 'assets/wood_rough.jpg', repeat: [2, 2]});
   mesh.material = wood.material; window.READY = [wood.ready];   // READY waits for every map
   CC0 maps (Poly Haven, find_asset gives the id), pass them as render_html assets:
   https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/<id>/<id>_diff_1k.jpg  (also _nor_gl_1k, _rough_1k;
   a few ids name the colour map _diffuse_1k: check the file list if _diff_ is missing). */
(function () {
  const FX = (window.FX = window.FX || {});
  FX.surface = function (THREE, o = {}) {
    const material = new THREE.MeshStandardMaterial({roughness: 1, metalness: o.metal || 0});
    const loader = new THREE.TextureLoader();
    const jobs = [['map', o.color], ['normalMap', o.normal], ['roughnessMap', o.rough]].filter(([, url]) => url).map(([slot, url]) =>
      loader.loadAsync(url).then((t) => {
        t.wrapS = t.wrapT = THREE.RepeatWrapping;
        t.repeat.set(...(o.repeat || [1, 1]));
        t.anisotropy = 8;
        if (slot === 'map') t.colorSpace = THREE.SRGBColorSpace;
        material[slot] = t;
        material.needsUpdate = true;
      }));
    return {material, ready: Promise.all(jobs)};
  };
})();
