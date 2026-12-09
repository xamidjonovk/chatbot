export const brands = [
  { id: "artel", name: "Artel" },
  { id: "shivaki", name: "Shivaki" },
  { id: "avalon", name: "Avalon" },
  { id: "samsung", name: "Samsung" },
  { id: "royal", name: "Royal" },
  { id: "vesta", name: "Vesta" },
] as const;

export const categories = [
  { id: "cooling", name: "Muzlatkichlar" },
  { id: "laundry", name: "Kir yuvish" },
  { id: "climate", name: "Konditsionerlar" },
  { id: "tv", name: "Televizorlar" },
  { id: "cooking", name: "Pishirish texnikasi" },
  { id: "cleaning", name: "Changyutkichlar" },
  { id: "water", name: "Suv isitgichlari" },
] as const;

type Brand = (typeof brands)[number];
type Category = (typeof categories)[number];

export type Product = {
  id: string;
  brand: Brand["id"];
  category: Category["id"];
  model: string;
  details: string;
  url: string;
};

const shop = "https://shop.artelelectronics.com/uz/product/";

export const products: readonly Product[] = [
  {
    id: "hd316", brand: "artel", category: "cooling", model: "HD 316FN",
    details: "243 litr · Eco-Frost",
    url: shop + "hd-316fn?slug=refregirator-artel-hd-316fn-eco-frost-243-l-wet-asphalt",
  },
  {
    id: "avalon", brand: "avalon", category: "tv", model: "B43MUA800",
    details: "43″ · UHD Smart TV",
    url: shop + "b43mua800?slug=televizor-avalon-b43mua800-43-uhd-smart-tv-kulrang",
  },
  {
    id: "shivaki", brand: "shivaki", category: "cooking", model: "6403-E",
    details: "Gaz plitasi · Elektr pech",
    url: shop + "6403?slug=range-shivaki-6403-gas-with-electric-oven-white",
  },
  {
    id: "shahrisabz", brand: "artel", category: "climate", model: "Shahrisabz",
    details: "12 000 BTU · Inverter",
    url: shop + "shahrisabz?slug=air-conditioner-artel-shahrisabz-12000-btu-inverter-white",
  },
  {
    id: "tc100p", brand: "artel", category: "laundry", model: "TC100P",
    details: "10 kg · Yarim avtomat",
    url: shop + "tc100p?slug=semi-automatic-washing-machine-artel-tc100p-10-kg-6-kg-15-min-white",
  },
  {
    id: "samsung", brand: "samsung", category: "tv", model: "UE43DU7100UXUZ",
    details: "43″ · Crystal UHD 4K",
    url: "https://www.samsung.com/uz_uz/tvs/uhd-4k-tv/du7000-43-inch-crystal-uhd-4k-tizen-os-smart-tv-ue43du7100uxuz/",
  },
  {
    id: "royal", brand: "royal", category: "water", model: "SHD WH 1,5",
    details: "50 litr · 1,5 kVt",
    url: shop + "shd-wh-15?slug=water-heater-royal-shd-wh-15-50-l-white",
  },
  {
    id: "vesta", brand: "vesta", category: "cooking", model: "MK 10",
    details: "Kombinatsiyalangan pech",
    url: "https://artelelectronics.com/uz/product/mk-10?variant=1667",
  },
  {
    id: "c2600", brand: "artel", category: "cleaning", model: "C2600",
    details: "430 aVt · Konteynerli",
    url: shop + "c2600?slug=vacuum-cleaner-artel-c2600-with-container-430-aw-black",
  },
  {
    id: "gwd0220", brand: "artel", category: "cooking", model: "GWD0220",
    details: "700 Vt · Raqamli boshqaruv",
    url: shop + "gwd0220?slug=microwave-oven-artel-gwd0220-700-w-digital-black",
  },
  {
    id: "apetito", brand: "artel", category: "cooking", model: "Apetito 01-G V1",
    details: "Gaz plitasi · Gaz pechi",
    url: shop + "apetito-01-g-v1?slug=range-artel-apetito-01-g-v1-gas-with-gas-oven-grey",
  },
];
