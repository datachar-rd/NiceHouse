import { Metadata } from "next"

export const metadata: Metadata = {
  title: "Política de Privacidad | NiceHouse RD",
  description: "Política de privacidad de NiceHouse RD - Cómo recopilamos, usamos y protegemos tu información personal.",
}

export default function PrivacyPage() {
  return (
    <main className="container mx-auto px-4 py-12 max-w-4xl">
      <div className="prose prose-lg dark:prose-invert max-w-none">
        <h1 className="text-3xl font-bold mb-2">Política de Privacidad</h1>
        <p className="text-muted-foreground mb-8">
          Última actualización: 17 de enero de 2026
        </p>

        <section className="mb-8">
          <h2 className="text-2xl font-semibold mb-4">1. Introducción</h2>
          <p className="text-muted-foreground mb-4">
            Bienvenido a NiceHouse RD (&quot;nosotros&quot;, &quot;nuestro&quot; o &quot;la Plataforma&quot;).
            Nos comprometemos a proteger tu privacidad y tus datos personales. Esta Política de
            Privacidad explica cómo recopilamos, usamos, divulgamos y protegemos tu información
            cuando utilizas nuestra plataforma web y aplicación móvil.
          </p>
          <p className="text-muted-foreground mb-4">
            Al utilizar NiceHouse RD, aceptas las prácticas descritas en esta política. Si no
            estás de acuerdo, te rogamos que no utilices nuestros servicios.
          </p>
        </section>

        <section className="mb-8">
          <h2 className="text-2xl font-semibold mb-4">2. Información que Recopilamos</h2>

          <h3 className="text-xl font-medium mb-3">2.1 Información que nos proporcionas directamente</h3>
          <ul className="list-disc pl-6 text-muted-foreground mb-4 space-y-2">
            <li><strong>Información de registro:</strong> Nombre completo, correo electrónico, número de teléfono y contraseña al crear tu cuenta.</li>
            <li><strong>Información de perfil:</strong> Foto de perfil, dirección, preferencias de búsqueda y datos de contacto adicionales.</li>
            <li><strong>Verificación de identidad:</strong> Cédula de identidad dominicana y documentos de verificación para usuarios que desean ser verificados.</li>
            <li><strong>Información de propiedades:</strong> Fotografías, videos, descripciones, precios, ubicación y características de las propiedades que publicas.</li>
            <li><strong>Comunicaciones:</strong> Mensajes que envías a otros usuarios, consultas de propiedades y comunicaciones con nuestro equipo de soporte.</li>
            <li><strong>Información financiera:</strong> Datos para simulaciones de hipoteca y cálculos financieros (no almacenamos datos de tarjetas de crédito).</li>
          </ul>

          <h3 className="text-xl font-medium mb-3">2.2 Información recopilada automáticamente</h3>
          <ul className="list-disc pl-6 text-muted-foreground mb-4 space-y-2">
            <li><strong>Información del dispositivo:</strong> Modelo, sistema operativo, identificadores únicos del dispositivo y configuración.</li>
            <li><strong>Información de ubicación:</strong> Con tu consentimiento explícito, recopilamos tu ubicación para mostrarte propiedades cercanas.</li>
            <li><strong>Datos de uso:</strong> Páginas visitadas, propiedades vistas, búsquedas realizadas, tiempo de permanencia y patrones de navegación.</li>
            <li><strong>Información de registro:</strong> Dirección IP, tipo de navegador, proveedor de servicios de internet, páginas de referencia y fechas/horas de acceso.</li>
            <li><strong>Cookies y tecnologías similares:</strong> Utilizamos cookies para mejorar tu experiencia. Consulta nuestra Política de Cookies para más detalles.</li>
          </ul>
        </section>

        <section className="mb-8">
          <h2 className="text-2xl font-semibold mb-4">3. Cómo Usamos tu Información</h2>
          <p className="text-muted-foreground mb-4">Utilizamos la información recopilada para:</p>
          <ul className="list-disc pl-6 text-muted-foreground mb-4 space-y-2">
            <li>Proporcionar, mantener y mejorar nuestros servicios de listado y búsqueda de propiedades.</li>
            <li>Procesar tu registro y gestionar tu cuenta de usuario.</li>
            <li>Personalizar tu experiencia mostrándote propiedades relevantes según tus preferencias.</li>
            <li>Facilitar la comunicación entre compradores, vendedores, arrendadores e inquilinos.</li>
            <li>Verificar identidades para prevenir fraudes y garantizar transacciones seguras.</li>
            <li>Enviar notificaciones sobre nuevas propiedades que coincidan con tus búsquedas guardadas.</li>
            <li>Enviar comunicaciones de marketing y promocionales (solo con tu consentimiento).</li>
            <li>Cumplir con obligaciones legales y regulatorias de la República Dominicana.</li>
            <li>Analizar tendencias de uso para mejorar la plataforma y desarrollar nuevas funcionalidades.</li>
            <li>Proteger contra actividades fraudulentas, abusivas o ilegales.</li>
          </ul>
        </section>

        <section className="mb-8">
          <h2 className="text-2xl font-semibold mb-4">4. Compartir Información</h2>
          <p className="text-muted-foreground mb-4">Podemos compartir tu información en las siguientes circunstancias:</p>
          <ul className="list-disc pl-6 text-muted-foreground mb-4 space-y-2">
            <li><strong>Con otros usuarios:</strong> Tu perfil público, información de contacto (cuando lo autorizas) y listados de propiedades son visibles para otros usuarios de la plataforma.</li>
            <li><strong>Con proveedores de servicios:</strong> Empresas que nos ayudan a operar la plataforma, incluyendo servicios de hosting (AWS), análisis, comunicaciones y atención al cliente.</li>
            <li><strong>Por requisitos legales:</strong> Cuando sea necesario para cumplir con la ley dominicana, responder a procesos legales, o proteger nuestros derechos y los de nuestros usuarios.</li>
            <li><strong>En transacciones corporativas:</strong> En caso de fusión, adquisición o venta de activos, tu información podría transferirse como parte de la transacción.</li>
            <li><strong>Con tu consentimiento:</strong> Compartiremos información adicional cuando nos autorices explícitamente.</li>
          </ul>
          <p className="text-muted-foreground mb-4 font-medium">
            No vendemos tu información personal a terceros para fines de marketing.
          </p>
        </section>

        <section className="mb-8">
          <h2 className="text-2xl font-semibold mb-4">5. Seguridad de los Datos</h2>
          <p className="text-muted-foreground mb-4">
            Implementamos medidas de seguridad técnicas y organizativas apropiadas para proteger
            tu información personal, incluyendo:
          </p>
          <ul className="list-disc pl-6 text-muted-foreground mb-4 space-y-2">
            <li>Encriptación de datos en tránsito mediante TLS/SSL.</li>
            <li>Encriptación de datos sensibles almacenados.</li>
            <li>Autenticación segura mediante AWS Cognito con soporte para autenticación multifactor.</li>
            <li>Acceso restringido a información personal solo a empleados autorizados.</li>
            <li>Monitoreo continuo de nuestros sistemas para detectar vulnerabilidades.</li>
            <li>Auditorías de seguridad periódicas.</li>
          </ul>
          <p className="text-muted-foreground mb-4">
            Sin embargo, ningún sistema es completamente seguro. No podemos garantizar la
            seguridad absoluta de tu información, aunque hacemos nuestro mejor esfuerzo para protegerla.
          </p>
        </section>

        <section className="mb-8">
          <h2 className="text-2xl font-semibold mb-4">6. Tus Derechos</h2>
          <p className="text-muted-foreground mb-4">
            De acuerdo con la legislación aplicable, tienes los siguientes derechos sobre tus datos personales:
          </p>
          <ul className="list-disc pl-6 text-muted-foreground mb-4 space-y-2">
            <li><strong>Acceso:</strong> Solicitar una copia de la información personal que tenemos sobre ti.</li>
            <li><strong>Rectificación:</strong> Corregir información incorrecta o incompleta en tu perfil.</li>
            <li><strong>Eliminación:</strong> Solicitar la eliminación de tu cuenta y datos asociados.</li>
            <li><strong>Oposición:</strong> Oponerte al procesamiento de tus datos para ciertos fines.</li>
            <li><strong>Portabilidad:</strong> Recibir tus datos en un formato estructurado y de uso común.</li>
            <li><strong>Retiro del consentimiento:</strong> Retirar tu consentimiento en cualquier momento para procesamiento basado en consentimiento.</li>
          </ul>
          <p className="text-muted-foreground mb-4">
            Para ejercer estos derechos, contáctanos a través de los medios indicados al final de esta política.
          </p>
        </section>

        <section className="mb-8">
          <h2 className="text-2xl font-semibold mb-4">7. Retención de Datos</h2>
          <p className="text-muted-foreground mb-4">
            Conservamos tu información personal mientras tu cuenta esté activa o según sea necesario
            para proporcionarte nuestros servicios. Después de la eliminación de tu cuenta:
          </p>
          <ul className="list-disc pl-6 text-muted-foreground mb-4 space-y-2">
            <li>Eliminaremos o anonimizaremos tu información personal en un plazo de 30 días.</li>
            <li>Podemos retener cierta información según lo requieran las leyes dominicanas (por ejemplo, para fines fiscales o legales).</li>
            <li>Las comunicaciones con otros usuarios pueden permanecer visibles para ellos.</li>
            <li>Los datos anonimizados para análisis estadísticos pueden conservarse indefinidamente.</li>
          </ul>
        </section>

        <section className="mb-8">
          <h2 className="text-2xl font-semibold mb-4">8. Servicios de Terceros</h2>
          <p className="text-muted-foreground mb-4">
            Nuestra plataforma utiliza servicios de terceros que tienen sus propias políticas de privacidad:
          </p>
          <ul className="list-disc pl-6 text-muted-foreground mb-4 space-y-2">
            <li><strong>Google Sign-In:</strong> Para autenticación con tu cuenta de Google.</li>
            <li><strong>AWS (Amazon Web Services):</strong> Para infraestructura en la nube y almacenamiento.</li>
            <li><strong>Firebase Cloud Messaging:</strong> Para notificaciones push en la aplicación móvil.</li>
            <li><strong>Servicios de mapas:</strong> Para mostrar ubicaciones de propiedades.</li>
          </ul>
          <p className="text-muted-foreground mb-4">
            Te recomendamos revisar las políticas de privacidad de estos servicios.
          </p>
        </section>

        <section className="mb-8">
          <h2 className="text-2xl font-semibold mb-4">9. Menores de Edad</h2>
          <p className="text-muted-foreground mb-4">
            NiceHouse RD no está dirigido a personas menores de 18 años. No recopilamos
            intencionalmente información de menores de edad. Si eres padre o tutor y crees
            que tu hijo nos ha proporcionado información personal, contáctanos inmediatamente
            para que podamos eliminarla.
          </p>
        </section>

        <section className="mb-8">
          <h2 className="text-2xl font-semibold mb-4">10. Transferencias Internacionales</h2>
          <p className="text-muted-foreground mb-4">
            Tu información puede ser transferida y almacenada en servidores ubicados fuera de
            la República Dominicana, principalmente en Estados Unidos (AWS). Nos aseguramos de
            que estas transferencias cumplan con las leyes de protección de datos aplicables y
            que existan salvaguardas apropiadas.
          </p>
        </section>

        <section className="mb-8">
          <h2 className="text-2xl font-semibold mb-4">11. Cambios a esta Política</h2>
          <p className="text-muted-foreground mb-4">
            Podemos actualizar esta Política de Privacidad periódicamente. Te notificaremos
            sobre cambios significativos mediante:
          </p>
          <ul className="list-disc pl-6 text-muted-foreground mb-4 space-y-2">
            <li>Un aviso destacado en nuestra plataforma.</li>
            <li>Un correo electrónico a la dirección asociada a tu cuenta.</li>
            <li>Una notificación en la aplicación móvil.</li>
          </ul>
          <p className="text-muted-foreground mb-4">
            Te recomendamos revisar esta política regularmente para estar informado sobre cómo protegemos tu información.
          </p>
        </section>

        <section className="mb-8">
          <h2 className="text-2xl font-semibold mb-4">12. Contacto</h2>
          <p className="text-muted-foreground mb-4">
            Si tienes preguntas sobre esta Política de Privacidad o sobre cómo manejamos tus datos,
            puedes contactarnos a través de:
          </p>
          <div className="bg-muted/50 rounded-lg p-6 mt-4">
            <p className="font-semibold text-foreground">NiceHouse RD</p>
            <p className="text-muted-foreground">Email: soporte@nicehouse.do</p>
            <p className="text-muted-foreground">Teléfono: (809) 123-4567</p>
            <p className="text-muted-foreground">Dirección: Santo Domingo, República Dominicana</p>
          </div>
        </section>

        <section className="mb-8">
          <h2 className="text-2xl font-semibold mb-4">13. Legislación Aplicable</h2>
          <p className="text-muted-foreground mb-4">
            Esta Política de Privacidad se rige por las leyes de la República Dominicana.
            Cualquier disputa relacionada con esta política será sometida a la jurisdicción
            de los tribunales competentes de Santo Domingo, República Dominicana.
          </p>
        </section>
      </div>
    </main>
  )
}
