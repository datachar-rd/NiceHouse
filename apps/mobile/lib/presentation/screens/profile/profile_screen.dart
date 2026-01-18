import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/theme.dart';
import '../../../core/constants/route_constants.dart';
import '../../providers/auth_provider.dart';

class ProfileScreen extends ConsumerWidget {
  const ProfileScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final authState = ref.watch(authProvider);
    final user = authState.user;

    return Scaffold(
      backgroundColor: AppTheme.backgroundColor,
      appBar: AppBar(
        title: const Text('Mi Perfil'),
        backgroundColor: Colors.white,
        elevation: 0,
        scrolledUnderElevation: 1,
        actions: [
          IconButton(
            icon: const Icon(Icons.settings_rounded),
            onPressed: () {
              // TODO: Navigate to settings
            },
          ),
        ],
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          children: [
            // User info card
            Container(
              width: double.infinity,
              padding: const EdgeInsets.all(20),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(16),
                boxShadow: [
                  BoxShadow(
                    color: Colors.black.withOpacity(0.05),
                    blurRadius: 10,
                    offset: const Offset(0, 2),
                  ),
                ],
              ),
              child: Column(
                children: [
                  // Avatar
                  CircleAvatar(
                    radius: 40,
                    backgroundColor: AppTheme.primaryColor.withOpacity(0.1),
                    child: user?.avatar != null
                        ? ClipRRect(
                            borderRadius: BorderRadius.circular(40),
                            child: Image.network(
                              user!.avatar!,
                              width: 80,
                              height: 80,
                              fit: BoxFit.cover,
                            ),
                          )
                        : Text(
                            user?.initials ?? 'U',
                            style: const TextStyle(
                              fontSize: 32,
                              fontWeight: FontWeight.w600,
                              color: AppTheme.primaryColor,
                            ),
                          ),
                  ),

                  const SizedBox(height: 16),

                  // Name
                  Text(
                    user?.fullName ?? 'Usuario',
                    style: Theme.of(context).textTheme.titleLarge?.copyWith(
                      color: AppTheme.textPrimary,
                      fontWeight: FontWeight.w600,
                    ),
                  ),

                  const SizedBox(height: 4),

                  // Email
                  Text(
                    user?.email ?? 'email@ejemplo.com',
                    style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                      color: AppTheme.textSecondary,
                    ),
                  ),
                ],
              ),
            ),

            const SizedBox(height: 24),

            // Management Dashboard
            _buildMenuSection(
              context,
              title: 'Panel de Gestión',
              items: [
                _MenuItem(
                  icon: Icons.add_home_work_rounded,
                  title: 'Publicar Propiedad',
                  onTap: () => context.push(RouteConstants.createProperty),
                ),
                _MenuItem(
                  icon: Icons.pie_chart_rounded,
                  title: 'Mi Portafolio de Inversión',
                  onTap: () => context.push(RouteConstants.portfolio),
                ),
                _MenuItem(
                  icon: Icons.bar_chart_rounded,
                  title: 'Analíticas de Mercado',
                  onTap: () => context.push(RouteConstants.analytics),
                ),
                _MenuItem(
                  icon: Icons.verified_user_rounded,
                  title: 'Centro de Verificación',
                  onTap: () {
                    // TODO: Navigate to verification
                  },
                ),
              ],
            ),

            const SizedBox(height: 16),

            // Menu items
            _buildMenuSection(
              context,
              title: 'Mi Cuenta',
              items: [
                _MenuItem(
                  icon: Icons.favorite_rounded,
                  title: 'Mis Favoritos',
                  onTap: () => context.push(RouteConstants.favorites),
                ),
                _MenuItem(
                  icon: Icons.person_outline_rounded,
                  title: 'Editar Perfil',
                  onTap: () {},
                ),
                _MenuItem(
                  icon: Icons.security_rounded,
                  title: 'Seguridad',
                  onTap: () {},
                ),
                _MenuItem(
                  icon: Icons.notifications_outlined,
                  title: 'Notificaciones',
                  onTap: () {},
                ),
              ],
            ),

            const SizedBox(height: 16),

            _buildMenuSection(
              context,
              title: 'Soporte',
              items: [
                _MenuItem(
                  icon: Icons.help_outline_rounded,
                  title: 'Ayuda y Soporte',
                  onTap: () {},
                ),
                _MenuItem(
                  icon: Icons.privacy_tip_outlined,
                  title: 'Política de Privacidad',
                  onTap: () {},
                ),
                _MenuItem(
                  icon: Icons.description_outlined,
                  title: 'Términos de Servicio',
                  onTap: () {},
                ),
              ],
            ),

            const SizedBox(height: 16),

            // Logout button
            Container(
              width: double.infinity,
              margin: const EdgeInsets.symmetric(vertical: 16),
              child: OutlinedButton.icon(
                onPressed: () async {
                  await ref.read(authProvider.notifier).logout();
                  if (context.mounted) {
                    context.go(RouteConstants.login);
                  }
                },
                icon: const Icon(Icons.logout_rounded),
                label: const Text('Cerrar Sesión'),
                style: OutlinedButton.styleFrom(
                  foregroundColor: AppTheme.errorColor,
                  side: const BorderSide(color: AppTheme.errorColor),
                  padding: const EdgeInsets.symmetric(vertical: 16),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildMenuSection(
    BuildContext context, {
    required String title,
    required List<_MenuItem> items,
  }) {
    return Container(
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withOpacity(0.05),
            blurRadius: 10,
            offset: const Offset(0, 2),
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Padding(
            padding: const EdgeInsets.all(16),
            child: Text(
              title,
              style: Theme.of(context).textTheme.titleMedium?.copyWith(
                color: AppTheme.textPrimary,
                fontWeight: FontWeight.w600,
              ),
            ),
          ),
          ListView.separated(
            shrinkWrap: true,
            physics: const NeverScrollableScrollPhysics(),
            itemCount: items.length,
            separatorBuilder: (context, index) =>
                Divider(height: 1, color: Colors.grey.shade200),
            itemBuilder: (context, index) {
              final item = items[index];
              return ListTile(
                leading: Icon(item.icon, color: AppTheme.textSecondary),
                title: Text(
                  item.title,
                  style: const TextStyle(color: AppTheme.textPrimary),
                ),
                trailing: const Icon(
                  Icons.chevron_right_rounded,
                  color: AppTheme.textTertiary,
                ),
                onTap: item.onTap,
              );
            },
          ),
        ],
      ),
    );
  }
}

class _MenuItem {
  final IconData icon;
  final String title;
  final VoidCallback onTap;

  _MenuItem({required this.icon, required this.title, required this.onTap});
}
