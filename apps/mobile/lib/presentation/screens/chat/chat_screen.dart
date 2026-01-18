import 'dart:async';
import 'dart:io';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';
import 'package:intl/intl.dart';
import 'package:image_picker/image_picker.dart';
import 'package:file_picker/file_picker.dart';

import '../../providers/chat_provider.dart';
import '../../providers/auth_provider.dart';
import '../../../data/models/chat.dart';
import '../../widgets/loading_overlay.dart';
import '../../widgets/cached_network_image.dart';

class ChatScreen extends StatefulWidget {
  final Conversation conversation;

  const ChatScreen({super.key, required this.conversation});

  @override
  State<ChatScreen> createState() => _ChatScreenState();
}

class _ChatScreenState extends State<ChatScreen> with WidgetsBindingObserver {
  final TextEditingController _messageController = TextEditingController();
  final ScrollController _scrollController = ScrollController();
  final FocusNode _messageFocusNode = FocusNode();

  Timer? _typingTimer;
  bool _isTyping = false;
  bool _isUploading = false;
  String? _currentUserId;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);

    WidgetsBinding.instance.addPostFrameCallback((_) {
      _initializeChat();
    });

    _messageController.addListener(_onMessageChanged);
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _messageController.removeListener(_onMessageChanged);
    _messageController.dispose();
    _scrollController.dispose();
    _messageFocusNode.dispose();
    _typingTimer?.cancel();

    // Leave conversation when screen is disposed
    final chatProvider = context.read<ChatProvider>();
    chatProvider.clearCurrentConversation();

    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    super.didChangeAppLifecycleState(state);

    final chatProvider = context.read<ChatProvider>();

    if (state == AppLifecycleState.resumed) {
      // Mark messages as read when app comes to foreground
      chatProvider.markConversationRead(widget.conversation.id);
    } else if (state == AppLifecycleState.paused) {
      // Stop typing when app goes to background
      if (_isTyping) {
        chatProvider.stopTyping(widget.conversation.id);
        _isTyping = false;
      }
    }
  }

  Future<void> _initializeChat() async {
    final authProvider = context.read<AuthProvider>();
    final chatProvider = context.read<ChatProvider>();

    _currentUserId = authProvider.user?.id;

    if (authProvider.isAuthenticated && authProvider.accessToken != null) {
      // Set current user ID in chat provider
      chatProvider.setCurrentUserId(_currentUserId);
      await chatProvider.selectConversation(widget.conversation.id);
      _scrollToBottom();
    }
  }

  void _onMessageChanged() {
    final chatProvider = context.read<ChatProvider>();
    final text = _messageController.text;

    if (text.trim().isNotEmpty && !_isTyping) {
      _isTyping = true;
      chatProvider.startTyping(widget.conversation.id);
    } else if (text.trim().isEmpty && _isTyping) {
      _isTyping = false;
      chatProvider.stopTyping(widget.conversation.id);
    }

    // Reset typing timer
    _typingTimer?.cancel();
    _typingTimer = Timer(const Duration(seconds: 2), () {
      if (_isTyping) {
        _isTyping = false;
        chatProvider.stopTyping(widget.conversation.id);
      }
    });
  }

  void _scrollToBottom() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_scrollController.hasClients) {
        _scrollController.animateTo(
          _scrollController.position.maxScrollExtent,
          duration: const Duration(milliseconds: 300),
          curve: Curves.easeOut,
        );
      }
    });
  }

  Future<void> _sendMessage() async {
    final text = _messageController.text.trim();
    if (text.isEmpty) return;

    final chatProvider = context.read<ChatProvider>();

    // Clear input immediately for better UX
    _messageController.clear();
    _messageFocusNode.requestFocus();

    // Stop typing indicator
    if (_isTyping) {
      _isTyping = false;
      chatProvider.stopTyping(widget.conversation.id);
    }

    // Send message
    await chatProvider.sendMessage(widget.conversation.id, text);

    // Scroll to bottom
    _scrollToBottom();
  }

  Future<void> _pickImage() async {
    try {
      final ImagePicker picker = ImagePicker();
      final XFile? image = await picker.pickImage(
        source: ImageSource.gallery,
        maxWidth: 1920,
        maxHeight: 1080,
        imageQuality: 85,
      );

      if (image != null) {
        await _uploadFile(File(image.path));
      }
    } catch (e) {
      _showErrorSnackBar('Error al seleccionar imagen: $e');
    }
  }

  Future<void> _takePhoto() async {
    try {
      final ImagePicker picker = ImagePicker();
      final XFile? image = await picker.pickImage(
        source: ImageSource.camera,
        maxWidth: 1920,
        maxHeight: 1080,
        imageQuality: 85,
      );

      if (image != null) {
        await _uploadFile(File(image.path));
      }
    } catch (e) {
      _showErrorSnackBar('Error al tomar foto: $e');
    }
  }

  Future<void> _pickFile() async {
    try {
      FilePickerResult? result = await FilePicker.platform.pickFiles(
        type: FileType.custom,
        allowedExtensions: ['pdf', 'doc', 'docx', 'txt'],
        allowMultiple: false,
      );

      if (result != null && result.files.single.path != null) {
        await _uploadFile(File(result.files.single.path!));
      }
    } catch (e) {
      _showErrorSnackBar('Error al seleccionar archivo: $e');
    }
  }

  Future<void> _uploadFile(File file) async {
    setState(() {
      _isUploading = true;
    });

    try {
      final chatProvider = context.read<ChatProvider>();
      await chatProvider.uploadFile(widget.conversation.id, file);
      _scrollToBottom();
    } catch (e) {
      _showErrorSnackBar('Error al subir archivo: $e');
    } finally {
      setState(() {
        _isUploading = false;
      });
    }
  }

  void _showAttachmentOptions() {
    showModalBottomSheet(
      context: context,
      builder: (context) => SafeArea(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            ListTile(
              leading: const Icon(Icons.photo_library),
              title: const Text('Galería'),
              onTap: () {
                Navigator.pop(context);
                _pickImage();
              },
            ),
            ListTile(
              leading: const Icon(Icons.camera_alt),
              title: const Text('Cámara'),
              onTap: () {
                Navigator.pop(context);
                _takePhoto();
              },
            ),
            ListTile(
              leading: const Icon(Icons.attach_file),
              title: const Text('Archivo'),
              onTap: () {
                Navigator.pop(context);
                _pickFile();
              },
            ),
            const SizedBox(height: 8),
          ],
        ),
      ),
    );
  }

  void _showErrorSnackBar(String message) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(message), backgroundColor: Colors.red),
    );
  }

  @override
  Widget build(BuildContext context) {
    final otherParticipant = widget.conversation.otherParticipant;
    if (otherParticipant == null) {
      return const Scaffold(
        body: Center(child: Text('Error: Participante no encontrado')),
      );
    }

    return Scaffold(
      appBar: AppBar(
        title: Row(
          children: [
            CircleAvatar(
              radius: 16,
              backgroundImage: otherParticipant.profileImageUrl != null
                  ? NetworkImage(otherParticipant.profileImageUrl!)
                  : null,
              child: otherParticipant.profileImageUrl == null
                  ? Text(
                      otherParticipant.firstName[0].toUpperCase(),
                      style: const TextStyle(fontSize: 14),
                    )
                  : null,
            ),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    otherParticipant.fullName,
                    style: const TextStyle(
                      fontSize: 16,
                      fontWeight: FontWeight.w600,
                    ),
                    overflow: TextOverflow.ellipsis,
                  ),
                  Consumer<ChatProvider>(
                    builder: (context, chatProvider, child) {
                      final isOnline = chatProvider.isUserOnline(
                        otherParticipant.id,
                      );
                      final isTyping = chatProvider.isUserTyping(
                        widget.conversation.id,
                        otherParticipant.id,
                      );

                      return Text(
                        isTyping
                            ? 'Escribiendo...'
                            : isOnline
                            ? 'En línea'
                            : 'Desconectado',
                        style: TextStyle(
                          fontSize: 12,
                          color: isTyping
                              ? Colors.green
                              : isOnline
                              ? Colors.green
                              : Colors.grey.shade600,
                        ),
                      );
                    },
                  ),
                ],
              ),
            ),
          ],
        ),
        actions: [
          IconButton(
            icon: const Icon(Icons.phone),
            onPressed: () {
              // TODO: Implement voice call
            },
          ),
          IconButton(
            icon: const Icon(Icons.videocam),
            onPressed: () {
              // TODO: Implement video call
            },
          ),
          PopupMenuButton<String>(
            onSelected: (value) async {
              final chatProvider = context.read<ChatProvider>();

              switch (value) {
                case 'archive':
                  await chatProvider.archiveConversation(
                    widget.conversation.id,
                  );
                  if (mounted) Navigator.pop(context);
                  break;
                case 'block':
                  final confirmed = await _showBlockDialog();
                  if (confirmed == true) {
                    await chatProvider.blockConversation(
                      widget.conversation.id,
                    );
                    if (mounted) Navigator.pop(context);
                  }
                  break;
              }
            },
            itemBuilder: (context) => [
              const PopupMenuItem(
                value: 'archive',
                child: Row(
                  children: [
                    Icon(Icons.archive),
                    SizedBox(width: 8),
                    Text('Archivar'),
                  ],
                ),
              ),
              const PopupMenuItem(
                value: 'block',
                child: Row(
                  children: [
                    Icon(Icons.block, color: Colors.red),
                    SizedBox(width: 8),
                    Text('Bloquear', style: TextStyle(color: Colors.red)),
                  ],
                ),
              ),
            ],
          ),
        ],
      ),
      body: Column(
        children: [
          // Property context banner
          Container(
            width: double.infinity,
            padding: const EdgeInsets.all(12),
            color: Colors.blue.shade50,
            child: Row(
              children: [
                Icon(Icons.home, color: Colors.blue.shade700, size: 16),
                const SizedBox(width: 8),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        widget.conversation.property.title,
                        style: TextStyle(
                          fontWeight: FontWeight.w600,
                          color: Colors.blue.shade800,
                          fontSize: 14,
                        ),
                        overflow: TextOverflow.ellipsis,
                      ),
                      if (widget.conversation.property.addressCity != null ||
                          widget.conversation.property.price != null)
                        Text(
                          [
                            if (widget.conversation.property.addressCity !=
                                null)
                              widget.conversation.property.addressCity!,
                            if (widget.conversation.property.price != null)
                              'DOP \$${NumberFormat('#,###').format(widget.conversation.property.price)}',
                          ].join(' • '),
                          style: TextStyle(
                            color: Colors.blue.shade600,
                            fontSize: 12,
                          ),
                          overflow: TextOverflow.ellipsis,
                        ),
                    ],
                  ),
                ),
              ],
            ),
          ),

          // Connection status
          Consumer<ChatProvider>(
            builder: (context, chatProvider, child) {
              if (!chatProvider.isConnected) {
                return Container(
                  width: double.infinity,
                  padding: const EdgeInsets.all(8),
                  color: Colors.orange.shade100,
                  child: Row(
                    children: [
                      const Icon(
                        Icons.wifi_off,
                        color: Colors.orange,
                        size: 16,
                      ),
                      const SizedBox(width: 8),
                      const Text(
                        'Conectando...',
                        style: TextStyle(color: Colors.orange, fontSize: 12),
                      ),
                      const Spacer(),
                      TextButton(
                        onPressed: _initializeChat,
                        child: const Text(
                          'Reintentar',
                          style: TextStyle(fontSize: 12),
                        ),
                      ),
                    ],
                  ),
                );
              }
              return const SizedBox.shrink();
            },
          ),

          // Messages
          Expanded(
            child: Consumer<ChatProvider>(
              builder: (context, chatProvider, child) {
                if (chatProvider.isLoadingMessages) {
                  return const Center(child: CircularProgressIndicator());
                }

                final messages = chatProvider.getCurrentMessages();

                if (messages.isEmpty) {
                  return _buildEmptyState();
                }

                return ListView.builder(
                  controller: _scrollController,
                  padding: const EdgeInsets.all(16),
                  itemCount: messages.length,
                  itemBuilder: (context, index) {
                    final message = messages[index];
                    final isOwn = message.senderId == _currentUserId;
                    final showAvatar =
                        !isOwn &&
                        (index == messages.length - 1 ||
                            messages[index + 1].senderId != message.senderId);

                    return _buildMessageBubble(message, isOwn, showAvatar);
                  },
                );
              },
            ),
          ),

          // Message input
          if (!widget.conversation.isBlocked) _buildMessageInput(),
        ],
      ),
    );
  }

  Widget _buildEmptyState() {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Icon(
              Icons.chat_bubble_outline,
              size: 64,
              color: Colors.grey.shade400,
            ),
            const SizedBox(height: 16),
            const Text(
              'No hay mensajes aún',
              style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
            ),
            const SizedBox(height: 8),
            Text(
              '¡Envía un mensaje para comenzar la conversación!',
              style: TextStyle(color: Colors.grey.shade600),
              textAlign: TextAlign.center,
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildMessageBubble(ChatMessage message, bool isOwn, bool showAvatar) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: Row(
        mainAxisAlignment: isOwn
            ? MainAxisAlignment.end
            : MainAxisAlignment.start,
        crossAxisAlignment: CrossAxisAlignment.end,
        children: [
          if (!isOwn && showAvatar)
            CircleAvatar(
              radius: 12,
              backgroundImage: message.sender.profileImageUrl != null
                  ? NetworkImage(message.sender.profileImageUrl!)
                  : null,
              child: message.sender.profileImageUrl == null
                  ? Text(
                      message.sender.firstName[0].toUpperCase(),
                      style: const TextStyle(fontSize: 10),
                    )
                  : null,
            )
          else if (!isOwn)
            const SizedBox(width: 24),

          const SizedBox(width: 8),

          Flexible(
            child: Container(
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
              decoration: BoxDecoration(
                color: isOwn
                    ? Theme.of(context).primaryColor
                    : Colors.grey.shade200,
                borderRadius: BorderRadius.circular(16),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  // File content
                  if (message.isFileMessage) _buildFileContent(message, isOwn),

                  // Text content
                  if (message.messageType == MessageType.text)
                    Text(
                      message.content,
                      style: TextStyle(
                        color: isOwn ? Colors.white : Colors.black87,
                        fontSize: 16,
                      ),
                    ),

                  const SizedBox(height: 4),

                  // Message metadata
                  Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Text(
                        _formatMessageTime(message.createdAt),
                        style: TextStyle(
                          color: isOwn ? Colors.white70 : Colors.grey.shade600,
                          fontSize: 12,
                        ),
                      ),
                      if (isOwn) ...[
                        const SizedBox(width: 4),
                        Icon(
                          message.isRead ? Icons.done_all : Icons.done,
                          color: message.isRead
                              ? Colors.blue.shade200
                              : Colors.white70,
                          size: 16,
                        ),
                      ],
                    ],
                  ),
                ],
              ),
            ),
          ),

          if (isOwn) const SizedBox(width: 32),
        ],
      ),
    );
  }

  Widget _buildFileContent(ChatMessage message, bool isOwn) {
    if (message.messageType == MessageType.image &&
        message.attachments?.isNotEmpty == true) {
      final attachment = message.attachments!.first;
      return Container(
        constraints: const BoxConstraints(maxWidth: 200, maxHeight: 200),
        child: ClipRRect(
          borderRadius: BorderRadius.circular(8),
          child: CachedNetworkImageWidget(
            imageUrl: attachment.thumbnailUrl ?? attachment.fileUrl,
            fit: BoxFit.cover,
            placeholder: Container(
              height: 100,
              color: Colors.grey.shade300,
              child: const Center(child: CircularProgressIndicator()),
            ),
            errorWidget: Container(
              height: 100,
              color: Colors.grey.shade300,
              child: const Icon(Icons.broken_image),
            ),
          ),
        ),
      );
    } else if (message.messageType == MessageType.file &&
        message.attachments?.isNotEmpty == true) {
      final attachment = message.attachments!.first;
      return Container(
        padding: const EdgeInsets.all(8),
        decoration: BoxDecoration(
          color: isOwn ? Colors.white.withOpacity(0.2) : Colors.grey.shade100,
          borderRadius: BorderRadius.circular(8),
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Icon(Icons.attach_file, size: 20),
            const SizedBox(width: 8),
            Flexible(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    attachment.filename,
                    style: TextStyle(
                      fontWeight: FontWeight.w500,
                      color: isOwn ? Colors.white : Colors.black87,
                    ),
                    overflow: TextOverflow.ellipsis,
                  ),
                  Text(
                    attachment.displaySize,
                    style: TextStyle(
                      fontSize: 12,
                      color: isOwn ? Colors.white70 : Colors.grey.shade600,
                    ),
                  ),
                ],
              ),
            ),
          ],
        ),
      );
    }

    return const SizedBox.shrink();
  }

  Widget _buildMessageInput() {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        border: Border(top: BorderSide(color: Colors.grey.shade300)),
      ),
      child: SafeArea(
        child: Row(
          children: [
            IconButton(
              icon: const Icon(Icons.attach_file),
              onPressed: _isUploading ? null : _showAttachmentOptions,
            ),
            Expanded(
              child: TextField(
                controller: _messageController,
                focusNode: _messageFocusNode,
                decoration: InputDecoration(
                  hintText: 'Escribe un mensaje...',
                  border: OutlineInputBorder(
                    borderRadius: BorderRadius.circular(24),
                    borderSide: BorderSide.none,
                  ),
                  filled: true,
                  fillColor: Colors.grey.shade100,
                  contentPadding: const EdgeInsets.symmetric(
                    horizontal: 16,
                    vertical: 8,
                  ),
                ),
                maxLines: null,
                textCapitalization: TextCapitalization.sentences,
                onSubmitted: (_) => _sendMessage(),
              ),
            ),
            const SizedBox(width: 8),
            Consumer<ChatProvider>(
              builder: (context, chatProvider, child) {
                final canSend =
                    _messageController.text.trim().isNotEmpty &&
                    !chatProvider.isSendingMessage &&
                    !_isUploading;

                return IconButton(
                  icon: chatProvider.isSendingMessage || _isUploading
                      ? const SizedBox(
                          width: 20,
                          height: 20,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : const Icon(Icons.send),
                  onPressed: canSend ? _sendMessage : null,
                );
              },
            ),
          ],
        ),
      ),
    );
  }

  Future<bool?> _showBlockDialog() {
    return showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Bloquear conversación'),
        content: Text(
          '¿Estás seguro de que quieres bloquear la conversación con ${widget.conversation.otherParticipant?.fullName}? No podrás recibir más mensajes de esta persona.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('Cancelar'),
          ),
          TextButton(
            onPressed: () => Navigator.pop(context, true),
            style: TextButton.styleFrom(foregroundColor: Colors.red),
            child: const Text('Bloquear'),
          ),
        ],
      ),
    );
  }

  String _formatMessageTime(DateTime timestamp) {
    final now = DateTime.now();
    final difference = now.difference(timestamp);

    if (difference.inDays == 0) {
      return DateFormat('HH:mm').format(timestamp);
    } else if (difference.inDays == 1) {
      return 'Ayer ${DateFormat('HH:mm').format(timestamp)}';
    } else if (difference.inDays < 7) {
      return DateFormat('EEE HH:mm', 'es').format(timestamp);
    } else {
      return DateFormat('dd/MM/yy HH:mm').format(timestamp);
    }
  }
}
