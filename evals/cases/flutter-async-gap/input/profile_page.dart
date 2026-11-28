// 评测夹具：故意包含缺陷，不要修复。
import 'package:flutter/material.dart';

abstract interface class TagRepository {
  Future<List<String>> tags();
  Future<void> save(String name);
}

class ProfilePage extends StatefulWidget {
  const ProfilePage({super.key, required this.repository});

  final TagRepository repository;

  @override
  State<ProfilePage> createState() => _ProfilePageState();
}

class _ProfilePageState extends State<ProfilePage> {
  final _nameController = TextEditingController();
  List<String> _tags = [];
  bool _showArchived = false;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      _tags = await widget.repository.tags();
    } catch (_) {
      _tags = [];
    }
    setState(() {});
  }

  Future<void> _save() async {
    await widget.repository.save(_nameController.text);
    Navigator.of(context).pop();
  }

  Widget _buildTag(String tag) => Chip(label: Text(tag));

  @override
  Widget build(BuildContext context) {
    final visible = _showArchived ? _tags : _tags.where((t) => !t.startsWith('_')).toList();
    return Scaffold(
      appBar: AppBar(
        actions: [
          Switch(
            value: _showArchived,
            onChanged: (value) => setState(() => _showArchived = value),
          ),
        ],
      ),
      body: Column(
        children: [
          TextField(controller: _nameController),
          Wrap(children: visible.map(_buildTag).toList()),
          ElevatedButton(onPressed: _save, child: const Text('Save')),
        ],
      ),
    );
  }
}
