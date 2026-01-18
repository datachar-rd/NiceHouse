import NextAuth from 'next-auth'
import Google from 'next-auth/providers/google'

const DEBUG = process.env.NODE_ENV !== 'production' || process.env.DEBUG_AUTH === 'true'

export const { handlers, signIn, signOut, auth } = NextAuth({
  providers: [
    Google({
      clientId: process.env.GOOGLE_CLIENT_ID!,
      clientSecret: process.env.GOOGLE_CLIENT_SECRET!,
    })
  ],
  session: { strategy: "jwt" },
  callbacks: {
    async signIn({ user, account }) {
      // TODO(auth-debug): Remove after production diagnosis - expires 2026-01-18
      if (DEBUG) {
        console.log('🔐 NextAuth signIn callback - User:', user.email)
        console.log('🔐 Account provider:', account?.provider)
      }

      // Sync with backend and get JWT
      const apiUrl = `${process.env.NEXT_PUBLIC_API_URL}/auth/google`
      if (DEBUG) console.log('🔐 Calling backend:', apiUrl)

      const res = await fetch(apiUrl, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          email: user.email,
          name: user.name,
          picture: user.image,
          google_id: account?.providerAccountId
        })
      })

      if (!res.ok) {
        console.error('🔐 Backend auth failed:', res.status, await res.text())
        return false
      }

      const dbUser = await res.json()
      if (DEBUG) console.log('🔐 Backend response - User ID:', dbUser.id, 'Has token:', !!dbUser.token)

      user.id = dbUser.id
      user.backendToken = dbUser.token
      return true
    },
    jwt({ token, user }) {
      if (user) {
        // TODO(auth-debug): Remove after production diagnosis - expires 2026-01-18
        if (DEBUG) console.log('🔐 JWT callback - Storing token for user:', user.email)
        token.id = user.id
        token.email = user.email
        token.backendToken = user.backendToken
      }
      return token
    },
    session({ session, token }) {
      // TODO(auth-debug): Remove after production diagnosis - expires 2026-01-18
      if (DEBUG) console.log('🔐 Session callback - Has backendToken:', !!token.backendToken)
      session.user.id = token.id as string
      session.accessToken = token.backendToken as string
      return session
    }
  }
})

export const { GET, POST } = handlers
