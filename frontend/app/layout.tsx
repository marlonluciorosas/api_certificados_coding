import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Cursos e eventos | Certifica+",
  description: "Encontre cursos e eventos acadêmicos disponíveis.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="pt-BR">
      <body>{children}</body>
    </html>
  );
}
