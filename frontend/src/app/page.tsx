import Image from "next/image";
import { ChatWorkspace } from "@/features/chat/chat-workspace";

export default function Home() {
  return (
    <ChatWorkspace
      intro={
        <div className="chat-intro">
          <div className="hero-photo" aria-hidden="true">
            <Image
              src="/appliances.webp"
              alt=""
              fill
              unoptimized
              loading="eager"
              fetchPriority="high"
            />
          </div>
          <div className="hero-copy">
            <h1 id="page-title">Artel servis yordamchisi</h1>
            <p>
              Qurilmangiz bo‘yicha javobni Excel jadvali va rasmiy manbadan
              toping.
            </p>
          </div>
        </div>
      }
    />
  );
}
