export default function Loading() {
  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50">
      <div className="flex flex-col items-center space-y-4">
        <div className="w-8 h-8 border-2 border-blue-600 border-t-transparent rounded-full animate-spin"></div>
        <div className="text-center">
          <h2 className="text-xl font-semibold text-gray-900 mb-2">
            Cargando NiceHouse RD
          </h2>
          <p className="text-gray-600">
            Preparando tu experiencia inmobiliaria...
          </p>
        </div>
      </div>
    </div>
  )
}
