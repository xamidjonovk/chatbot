"use client";

import Image from "next/image";
import {
  ArrowDown, ArrowUpRight, Droplets, Grid2X2, Microwave, Refrigerator,
  Search, Snowflake, Tv, WashingMachine, Wind, X,
} from "lucide-react";
import { useState } from "react";
import { brands, categories, products, type Product } from "./products";

const categoryIcons = {
  cooling: Refrigerator, laundry: WashingMachine, climate: Snowflake,
  tv: Tv, cooking: Microwave, cleaning: Wind, water: Droplets,
};
const INITIAL_COUNT = 4;

function searchTerms(value: string) {
  return value.toLowerCase().replace(/[’‘ʼʻ'-]/g, "").split(/\s+/).filter(Boolean);
}

function ProductCard({ product }: { product: Product }) {
  const brand = brands.find(({ id }) => id === product.brand)!.name;
  const category = categories.find(({ id }) => id === product.category)!.name;
  const title = `${brand} ${product.model}`;

  return (
    <li>
      <a className="product-card" href={product.url} target="_blank" rel="noreferrer">
        <div className="product-image">
          <picture>
            <source media="(max-width: 600px)" srcSet={`/media/${product.id}-mobile.webp`} />
            <Image src={`/media/${product.id}.webp`} alt={title} width={570} height={420} unoptimized
              data-source="supplier" data-subject={title} />
          </picture>
        </div>
        <div className="product-info">
          <p>{category}</p>
          <h3>{title}</h3>
          <p>{product.details}</p>
          <span className="product-arrow" aria-hidden="true"><ArrowUpRight size={19} /></span>
          <span className="sr-only">Rasmiy sahifa yangi varaqda ochiladi</span>
        </div>
      </a>
    </li>
  );
}

export function ProductCatalog() {
  const [category, setCategory] = useState<Product["category"] | null>(null);
  const [brand, setBrand] = useState<Product["brand"] | null>(null);
  const [query, setQuery] = useState("");
  const [expanded, setExpanded] = useState(false);

  const terms = searchTerms(query);
  const filtered = products.filter((product) => {
    if (brand && product.brand !== brand) return false;
    if (category && product.category !== category) return false;
    const categoryName = categories.find(({ id }) => id === product.category)?.name;
    const words = searchTerms(`${product.brand} ${product.model} ${categoryName} ${product.details}`);
    const compact = words.join("");
    return terms.every((term) => compact.includes(term));
  });
  const visible = expanded ? filtered : filtered.slice(0, INITIAL_COUNT);
  const hasFilters = Boolean(category || brand || query);

  function clearFilters() {
    setCategory(null);
    setBrand(null);
    setQuery("");
    setExpanded(false);
  }

  return (
    <section className="catalog-section" id="katalog" aria-labelledby="catalog-title">
      <div className="wrap">
        <div className="catalog-head">
          <div>
            <h2 id="catalog-title">Mahsulotlar katalogi</h2>
            <p>Texnikani toifa, brend yoki model bo‘yicha toping.</p>
          </div>
          <div className="catalog-search">
            <label htmlFor="catalog-search">Mahsulot qidirish</label>
            <Search size={19} aria-hidden="true" />
            <input id="catalog-search" type="search" placeholder="Model yoki brend" value={query} onChange={(event) => {
              setQuery(event.target.value);
              setExpanded(false);
            }} />
          </div>
        </div>

        <div className="category-list" role="group" aria-label="Mahsulot toifasi">
          <button type="button" aria-pressed={category === null} onClick={() => {
            setCategory(null);
            setExpanded(false);
          }}><Grid2X2 size={19} aria-hidden="true" /> Barchasi</button>
          {categories.map(({ id, name }) => {
            const Icon = categoryIcons[id];
            return (
              <button key={id} type="button" aria-pressed={category === id} onClick={() => {
                setCategory(category === id ? null : id);
                setExpanded(false);
              }}>
                <Icon size={19} aria-hidden="true" /> {name}
              </button>
            );
          })}
        </div>

        <div className="brand-list" id="brendlar" role="group" aria-label="Brendlar">
          <span className="brand-list-label">Brendlar</span>
          {brands.map(({ id, name }) => (
            <button className="brand-filter" key={id} type="button" aria-pressed={brand === id} aria-label={name} onClick={() => {
              setBrand(brand === id ? null : id);
              setExpanded(false);
            }}>
              <Image src={`/media/${id}-logo.svg`} alt="" width={84} height={36} unoptimized />
            </button>
          ))}
        </div>

        <div className="results-bar">
          <p role="status">{filtered.length} ta mahsulot</p>
          {hasFilters && <button type="button" onClick={clearFilters}><X size={15} aria-hidden="true" /> Filtrlarni tozalash</button>}
        </div>
        {visible.length > 0 ? (
          <ul className="product-grid" id="product-grid">
            {visible.map((product) => <ProductCard key={product.id} product={product} />)}
          </ul>
        ) : (
          <p className="empty-results">Mahsulot topilmadi. Boshqa model yoki toifani tanlang.</p>
        )}
        <div className="catalog-actions">
          {filtered.length > INITIAL_COUNT && (
            <button type="button" className="btn btn--secondary catalog-more" aria-expanded={expanded}
              aria-controls="product-grid" onClick={() => setExpanded((showAll) => !showAll)}>
              {expanded ? "Ro‘yxatni qisqartirish" : "Barcha mahsulotlarni ko‘rish"}
              <ArrowDown size={17} className={expanded ? "arrow-up" : undefined} aria-hidden="true" />
            </button>
          )}
          <a className="btn btn--secondary" href="https://shop.artelelectronics.com/uz/catalog">
            Rasmiy katalogni ochish <ArrowUpRight size={16} aria-hidden="true" />
          </a>
        </div>
      </div>
    </section>
  );
}
