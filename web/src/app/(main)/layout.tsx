import type { ReactNode } from "react";
import { Header } from "@/components/header";
import { AuthGate } from "@/components/layouts/auth-gate";
import { Footer } from "@/components/layouts/footer/footer";
import { MainLayout } from "@/components/layouts/main-layout";
import { MobileBottomNav } from "@/components/layouts/navigation/mobile-bottom-nav";
import { siteConfig } from "@/config/site.config";
import { FooterUsagi } from "@/features/usagi/server/components/footer-usagi";
import { getFooterUsagiSlot } from "@/features/usagi/server/loaders/get-footer-usagi-slot";

export default async function MainGroupLayout({
  children,
}: Readonly<{
  children: ReactNode;
}>) {
  // 高山市版: フッターの兎の場所は、サーバーで最終更新日から選ぶ
  const usagiSlot = await getFooterUsagiSlot();

  return (
    <>
      {(siteConfig.features.aiChat || siteConfig.features.aiInterview) && (
        <AuthGate />
      )}

      <MainLayout>
        <Header />
        <main className="min-h-dvh md:min-h-[calc(100dvh-96px)] bg-mirai-surface">
          {children}
        </main>
        <Footer usagi={<FooterUsagi slot={usagiSlot} />} />
        {siteConfig.homeLayout === "archive" && <MobileBottomNav />}
      </MainLayout>
    </>
  );
}
