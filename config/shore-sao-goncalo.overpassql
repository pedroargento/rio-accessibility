// São Gonçalo including Itaoca and Pedrinhas
// Beach and public access review. Keep all access tags, including restrictions.
[out:xml][timeout:120][bbox:-22.896,-43.170,-22.725,-42.965];
(
  nwr["natural"="beach"];
  nwr["leisure"="beach_resort"];
  nwr["leisure"="swimming_area"];
  way["natural"="coastline"];
)->.shore;
(
  .shore;
  way["highway"](around.shore:200);
  node["barrier"](around.shore:200);
  way["barrier"](around.shore:200);
  node["entrance"](around.shore:200);
  node["highway"="crossing"](around.shore:200);
  node["access"](around.shore:200);
);
(._;>>;);
out meta;
