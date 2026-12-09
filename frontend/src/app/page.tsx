import Image from "next/image";
import { ArrowDown, ArrowUpRight, BookOpen, Headset, ShieldCheck } from "lucide-react";
import { ProductCatalog } from "@/features/catalog/product-catalog";
import { SiteHeader } from "@/features/catalog/site-header";
import { ChatWorkspace } from "@/features/chat/chat-workspace";

const supportLinks = [
  { icon: Headset, label: "Servis markazlari", href: "https://artelelectronics.com/service" },
  { icon: ShieldCheck, label: "Kafolat shartlari", href: "https://artelelectronics.com/warranty" },
  { icon: BookOpen, label: "Foydalanish qo‘llanmalari", href: "https://artelelectronics.com/download-instructions" },
];

export default function Home() {
  return (
    <>
      {/* Product stage, brand palette, Bricolage Grotesque and Figtree, split nav,
          arrow buttons, brand band, type-led close, columns footer, picture-develops. */}
      <SiteHeader />
      <main id="top" tabIndex={-1}>
        <section className="hero hero--product" data-enter="" aria-labelledby="hero-title">
          <div className="wrap hero__in">
            <div className="hero-text">
              <div className="hero__head">
                <h1 id="hero-title">Uy uchun <span>maishiy texnika</span></h1>
                <div className="hero-intro">
                  <p className="hero__lead">Oshxona, mehmonxona va uy parvarishi uchun 6 brendning qurilmalari bir katalogda.</p>
                  <a href="#katalog" className="btn btn--primary">Katalogni ko‘rish <ArrowDown size={18} aria-hidden="true" /></a>
                </div>
              </div>
              <picture className="hero__stage" data-moment="picture-develops">
                <source media="(max-width: 600px)" srcSet="/media/home-mobile.webp" />
                <Image src="/media/home.webp" alt="Maishiy texnika joylashgan yorug‘ oshxona" width={1920} height={742} unoptimized loading="eager" fetchPriority="high" data-source="illustration" data-subject="oshxonadagi maishiy texnika" />
              </picture>
            </div>
          </div>
        </section>
        <ProductCatalog />
      </main>

      <footer className="site-footer closing" id="servis">
        <div className="wrap">
          <div className="footer-main">
            <div>
              <h2>Texnikaga yordam</h2>
              <p>Qurilmangiz uchun kafolat, servis yoki qo‘llanmani toping.</p>
            </div>
            <ul>
              {supportLinks.map(({ icon: Icon, href, label }) => (
                <li key={href}>
                  <a href={href}>
                    <Icon size={20} aria-hidden="true" /> {label}
                    <ArrowUpRight size={17} aria-hidden="true" />
                  </a>
                </li>
              ))}
            </ul>
          </div>
          <div className="footer-bottom">
            <span>Codify · O‘quv loyihasi</span>
            <a href="https://artelelectronics.com/uz/about-company">Mahsulot rasmlari va brend belgilari Artel Electronics va Samsung kataloglaridan.</a>
          </div>
          <ChatWorkspace />
        </div>
      </footer>
    </>
  );
}
