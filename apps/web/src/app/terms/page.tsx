import { Metadata } from "next"

export const metadata: Metadata = {
  title: "Términos y Condiciones | NiceHouse RD",
  description: "Términos y condiciones de uso de NiceHouse RD - Plataforma inmobiliaria de República Dominicana.",
}

export default function TermsPage() {
  return (
    <main className="container mx-auto px-4 py-12 max-w-4xl">
      <div className="prose prose-lg dark:prose-invert max-w-none">
        <h1 className="text-3xl font-bold mb-2">Términos y Condiciones de Uso</h1>
        <p className="text-muted-foreground mb-8">
          Última actualización: 17 de enero de 2026
        </p>

        <section className="mb-8">
          <h2 className="text-2xl font-semibold mb-4">1. Aceptación de los Términos</h2>
          <p className="text-muted-foreground mb-4">
            Al acceder y utilizar NiceHouse RD (&quot;la Plataforma&quot;), ya sea a través de nuestra
            página web o aplicación móvil, aceptas cumplir con estos Términos y Condiciones de Uso.
            Si no estás de acuerdo con alguno de estos términos, no debes utilizar nuestros servicios.
          </p>
          <p className="text-muted-foreground mb-4">
            Nos reservamos el derecho de modificar estos términos en cualquier momento. Los cambios
            entrarán en vigor inmediatamente después de su publicación. Tu uso continuado de la
            Plataforma constituye tu aceptación de los términos modificados.
          </p>
        </section>

        <section className="mb-8">
          <h2 className="text-2xl font-semibold mb-4">2. Descripción del Servicio</h2>
          <p className="text-muted-foreground mb-4">
            NiceHouse RD es una plataforma inmobiliaria que conecta a compradores, vendedores,
            arrendadores e inquilinos de propiedades en la República Dominicana. Nuestros servicios incluyen:
          </p>
          <ul className="list-disc pl-6 text-muted-foreground mb-4 space-y-2">
            <li>Publicación y búsqueda de propiedades en venta o alquiler.</li>
            <li>Herramientas de comunicación entre usuarios interesados.</li>
            <li>Calculadoras financieras y simuladores de hipoteca.</li>
            <li>Sistema de verificación de identidad y propiedades.</li>
            <li>Alertas de nuevas propiedades según criterios de búsqueda.</li>
            <li>Información sobre el mercado inmobiliario dominicano.</li>
          </ul>
          <p className="text-muted-foreground mb-4">
            NiceHouse RD actúa únicamente como intermediario tecnológico. No somos parte en las
            transacciones inmobiliarias que se realicen entre usuarios y no garantizamos la
            concreción de ninguna operación.
          </p>
        </section>

        <section className="mb-8">
          <h2 className="text-2xl font-semibold mb-4">3. Registro y Cuenta de Usuario</h2>

          <h3 className="text-xl font-medium mb-3">3.1 Requisitos de registro</h3>
          <p className="text-muted-foreground mb-4">Para utilizar ciertos servicios de la Plataforma, debes:</p>
          <ul className="list-disc pl-6 text-muted-foreground mb-4 space-y-2">
            <li>Ser mayor de 18 años de edad.</li>
            <li>Proporcionar información veraz, precisa y actualizada.</li>
            <li>Mantener la confidencialidad de tu contraseña y credenciales de acceso.</li>
            <li>Notificarnos inmediatamente de cualquier uso no autorizado de tu cuenta.</li>
          </ul>

          <h3 className="text-xl font-medium mb-3">3.2 Verificación de identidad</h3>
          <p className="text-muted-foreground mb-4">
            Ofrecemos un sistema opcional de verificación de identidad mediante cédula dominicana.
            Los usuarios verificados reciben una insignia que aumenta la confianza de otros usuarios.
            La verificación no garantiza la veracidad de las publicaciones ni la conducta del usuario.
          </p>

          <h3 className="text-xl font-medium mb-3">3.3 Responsabilidad de la cuenta</h3>
          <p className="text-muted-foreground mb-4">
            Eres responsable de todas las actividades que ocurran bajo tu cuenta. NiceHouse RD
            no será responsable por pérdidas derivadas del uso no autorizado de tu cuenta.
          </p>
        </section>

        <section className="mb-8">
          <h2 className="text-2xl font-semibold mb-4">4. Publicación de Propiedades</h2>

          <h3 className="text-xl font-medium mb-3">4.1 Requisitos de las publicaciones</h3>
          <p className="text-muted-foreground mb-4">Al publicar una propiedad, declaras y garantizas que:</p>
          <ul className="list-disc pl-6 text-muted-foreground mb-4 space-y-2">
            <li>Tienes autorización legal para publicar la propiedad (propietario, apoderado o agente autorizado).</li>
            <li>La información proporcionada es veraz, precisa y actualizada.</li>
            <li>Las fotografías y videos corresponden a la propiedad anunciada.</li>
            <li>El precio indicado refleja las condiciones reales de la oferta.</li>
            <li>La propiedad cumple con las leyes y regulaciones dominicanas.</li>
            <li>No existe impedimento legal para la venta o alquiler de la propiedad.</li>
          </ul>

          <h3 className="text-xl font-medium mb-3">4.2 Contenido prohibido</h3>
          <p className="text-muted-foreground mb-4">Está prohibido publicar:</p>
          <ul className="list-disc pl-6 text-muted-foreground mb-4 space-y-2">
            <li>Propiedades que no existen o información falsa.</li>
            <li>Contenido que infrinja derechos de propiedad intelectual de terceros.</li>
            <li>Material ofensivo, discriminatorio o ilegal.</li>
            <li>Propiedades para las cuales no tienes autorización.</li>
            <li>Publicidad engañosa o información que induzca a error.</li>
            <li>Datos de contacto o enlaces a sitios externos no autorizados.</li>
          </ul>

          <h3 className="text-xl font-medium mb-3">4.3 Moderación de contenido</h3>
          <p className="text-muted-foreground mb-4">
            Nos reservamos el derecho de revisar, editar o eliminar cualquier publicación que
            viole estos términos, sin previo aviso y sin obligación de justificación.
          </p>
        </section>

        <section className="mb-8">
          <h2 className="text-2xl font-semibold mb-4">5. Uso Aceptable</h2>
          <p className="text-muted-foreground mb-4">Al utilizar NiceHouse RD, te comprometes a:</p>
          <ul className="list-disc pl-6 text-muted-foreground mb-4 space-y-2">
            <li>Utilizar la Plataforma solo para fines legítimos relacionados con bienes raíces.</li>
            <li>No interferir con el funcionamiento normal de la Plataforma.</li>
            <li>No intentar acceder a cuentas de otros usuarios sin autorización.</li>
            <li>No utilizar la Plataforma para enviar spam o comunicaciones no solicitadas.</li>
            <li>No recopilar información de otros usuarios sin su consentimiento.</li>
            <li>No utilizar robots, scrapers u otros métodos automatizados para acceder a la Plataforma.</li>
            <li>Respetar a otros usuarios y mantener una conducta profesional en las comunicaciones.</li>
          </ul>
        </section>

        <section className="mb-8">
          <h2 className="text-2xl font-semibold mb-4">6. Propiedad Intelectual</h2>

          <h3 className="text-xl font-medium mb-3">6.1 Derechos de NiceHouse RD</h3>
          <p className="text-muted-foreground mb-4">
            Todos los derechos de propiedad intelectual sobre la Plataforma, incluyendo pero no
            limitado a diseño, código, logotipos, marcas y contenido original, son propiedad
            exclusiva de NiceHouse RD o sus licenciantes.
          </p>

          <h3 className="text-xl font-medium mb-3">6.2 Contenido del usuario</h3>
          <p className="text-muted-foreground mb-4">
            Al publicar contenido en la Plataforma, nos otorgas una licencia no exclusiva,
            mundial, libre de regalías para usar, reproducir, modificar y mostrar dicho
            contenido con el fin de operar y promocionar la Plataforma.
          </p>
          <p className="text-muted-foreground mb-4">
            Conservas todos los derechos sobre tu contenido original. Eres responsable de
            asegurar que tienes los derechos necesarios para publicar el contenido.
          </p>
        </section>

        <section className="mb-8">
          <h2 className="text-2xl font-semibold mb-4">7. Limitación de Responsabilidad</h2>

          <h3 className="text-xl font-medium mb-3">7.1 Servicios &quot;tal cual&quot;</h3>
          <p className="text-muted-foreground mb-4">
            La Plataforma se proporciona &quot;tal cual&quot; y &quot;según disponibilidad&quot;. No garantizamos
            que los servicios serán ininterrumpidos, seguros o libres de errores.
          </p>

          <h3 className="text-xl font-medium mb-3">7.2 Transacciones entre usuarios</h3>
          <p className="text-muted-foreground mb-4">
            NiceHouse RD no es parte en las transacciones inmobiliarias entre usuarios.
            No verificamos la exactitud de las publicaciones ni garantizamos la calidad,
            seguridad o legalidad de las propiedades anunciadas.
          </p>
          <p className="text-muted-foreground mb-4">
            Recomendamos encarecidamente que antes de cualquier transacción:
          </p>
          <ul className="list-disc pl-6 text-muted-foreground mb-4 space-y-2">
            <li>Verifiques la titularidad de la propiedad en el Registro de Títulos correspondiente.</li>
            <li>Consultes con un abogado especializado en derecho inmobiliario.</li>
            <li>Realices una inspección física de la propiedad.</li>
            <li>Verifiques que no existan gravámenes o cargas sobre la propiedad.</li>
          </ul>

          <h3 className="text-xl font-medium mb-3">7.3 Exclusión de daños</h3>
          <p className="text-muted-foreground mb-4">
            En la máxima medida permitida por la ley, NiceHouse RD no será responsable por
            daños directos, indirectos, incidentales, especiales o consecuentes que resulten
            del uso o la imposibilidad de uso de la Plataforma.
          </p>
        </section>

        <section className="mb-8">
          <h2 className="text-2xl font-semibold mb-4">8. Indemnización</h2>
          <p className="text-muted-foreground mb-4">
            Aceptas indemnizar y mantener indemne a NiceHouse RD, sus directores, empleados
            y afiliados de cualquier reclamación, demanda, pérdida o daño (incluyendo honorarios
            legales) que surja de:
          </p>
          <ul className="list-disc pl-6 text-muted-foreground mb-4 space-y-2">
            <li>Tu uso de la Plataforma.</li>
            <li>Tu violación de estos Términos y Condiciones.</li>
            <li>Tu violación de derechos de terceros.</li>
            <li>Contenido que publiques en la Plataforma.</li>
          </ul>
        </section>

        <section className="mb-8">
          <h2 className="text-2xl font-semibold mb-4">9. Suspensión y Terminación</h2>
          <p className="text-muted-foreground mb-4">
            Nos reservamos el derecho de suspender o terminar tu acceso a la Plataforma,
            con o sin previo aviso, por cualquier motivo, incluyendo:
          </p>
          <ul className="list-disc pl-6 text-muted-foreground mb-4 space-y-2">
            <li>Violación de estos Términos y Condiciones.</li>
            <li>Conducta que consideremos perjudicial para otros usuarios o para la Plataforma.</li>
            <li>Solicitud de autoridades legales o gubernamentales.</li>
            <li>Cese o modificación sustancial de los servicios.</li>
          </ul>
          <p className="text-muted-foreground mb-4">
            Puedes cancelar tu cuenta en cualquier momento desde la configuración de tu perfil
            o contactando a nuestro equipo de soporte.
          </p>
        </section>

        <section className="mb-8">
          <h2 className="text-2xl font-semibold mb-4">10. Disputas entre Usuarios</h2>
          <p className="text-muted-foreground mb-4">
            En caso de disputas entre usuarios, NiceHouse RD podrá, a su discreción:
          </p>
          <ul className="list-disc pl-6 text-muted-foreground mb-4 space-y-2">
            <li>Facilitar la comunicación entre las partes.</li>
            <li>Proporcionar información sobre el historial de interacciones en la Plataforma.</li>
            <li>Suspender temporalmente las cuentas involucradas mientras se resuelve la disputa.</li>
          </ul>
          <p className="text-muted-foreground mb-4">
            Sin embargo, no estamos obligados a intervenir en disputas y no seremos responsables
            por su resolución. Las partes deben resolver sus diferencias directamente o a través
            de los canales legales apropiados.
          </p>
        </section>

        <section className="mb-8">
          <h2 className="text-2xl font-semibold mb-4">11. Comunicaciones</h2>
          <p className="text-muted-foreground mb-4">
            Al registrarte en la Plataforma, aceptas recibir comunicaciones de nuestra parte,
            incluyendo:
          </p>
          <ul className="list-disc pl-6 text-muted-foreground mb-4 space-y-2">
            <li>Notificaciones relacionadas con tu cuenta y actividad.</li>
            <li>Alertas de propiedades según tus búsquedas guardadas.</li>
            <li>Información sobre actualizaciones de los servicios.</li>
            <li>Comunicaciones de marketing (puedes optar por no recibirlas).</li>
          </ul>
        </section>

        <section className="mb-8">
          <h2 className="text-2xl font-semibold mb-4">12. Legislación Aplicable y Jurisdicción</h2>
          <p className="text-muted-foreground mb-4">
            Estos Términos y Condiciones se rigen por las leyes de la República Dominicana.
            Cualquier disputa relacionada con estos términos o con el uso de la Plataforma
            será sometida a la jurisdicción exclusiva de los tribunales competentes de
            Santo Domingo, República Dominicana.
          </p>
        </section>

        <section className="mb-8">
          <h2 className="text-2xl font-semibold mb-4">13. Disposiciones Generales</h2>

          <h3 className="text-xl font-medium mb-3">13.1 Acuerdo completo</h3>
          <p className="text-muted-foreground mb-4">
            Estos Términos y Condiciones, junto con la Política de Privacidad, constituyen
            el acuerdo completo entre tú y NiceHouse RD respecto al uso de la Plataforma.
          </p>

          <h3 className="text-xl font-medium mb-3">13.2 Divisibilidad</h3>
          <p className="text-muted-foreground mb-4">
            Si alguna disposición de estos términos es declarada inválida o inaplicable,
            las demás disposiciones permanecerán en pleno vigor y efecto.
          </p>

          <h3 className="text-xl font-medium mb-3">13.3 Renuncia</h3>
          <p className="text-muted-foreground mb-4">
            La falta de ejercicio de cualquier derecho bajo estos términos no constituirá
            una renuncia a dicho derecho.
          </p>
        </section>

        <section className="mb-8">
          <h2 className="text-2xl font-semibold mb-4">14. Contacto</h2>
          <p className="text-muted-foreground mb-4">
            Si tienes preguntas sobre estos Términos y Condiciones, puedes contactarnos:
          </p>
          <div className="bg-muted/50 rounded-lg p-6 mt-4">
            <p className="font-semibold text-foreground">NiceHouse RD</p>
            <p className="text-muted-foreground">Email: soporte@nicehouse.do</p>
            <p className="text-muted-foreground">Teléfono: (809) 123-4567</p>
            <p className="text-muted-foreground">Dirección: Santo Domingo, República Dominicana</p>
          </div>
        </section>
      </div>
    </main>
  )
}
