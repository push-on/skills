/* Narratives motion curves. Load after gsap and assets/vendor/CustomEase.min.js.
 * expo.out = entrances and number pops, nmSoftOut = card and label slide-ins,
 * expo.in = exits, expo.inOut = A-to-B moves, nmMoveSoft = gentle repositions. */
gsap.registerPlugin(CustomEase);
CustomEase.create("nmSoftOut", "M0,0 C0.2,0 0.05,1 1,1");
CustomEase.create("nmMoveSoft", "M0,0 C0.65,0 0.25,1 1,1");
