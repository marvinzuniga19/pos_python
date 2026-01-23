try:
    from config.database import SessionLocal, Venta, DetalleVenta, Producto
    from pos_system.models.entities import Venta as OldVenta, DetalleVenta as OldDetalleVenta
    
    # Crear una venta de prueba
    db = SessionLocal()
    
    # Buscar un producto
    producto = db.query(Producto).first()
    if not producto:
        print('❌ No hay productos para crear venta de prueba')
        db.close()
        exit(1)
    
    print(f'✅ Producto de prueba: {producto.nombre}')
    
    # Crear venta de prueba
    from datetime import datetime
    import uuid
    
    new_venta = Venta(
        id=str(uuid.uuid4()),
        cliente='Cliente de prueba',
        subtotal=float(producto.precio),
        iva_porcentaje=15.0,
        iva_monto=float(producto.precio) * 0.15,
        total=float(producto.precio) * 1.15,
        forma_pago='efectivo',
        estado='completada',
        fecha=datetime.now()
    )
    
    db.add(new_venta)
    db.flush()  # Para obtener el ID
    
    # Crear detalle
    new_detalle = DetalleVenta(
        venta_id=new_venta.id,
        producto_id=producto.id,
        cantidad=1,
        precio_unitario=float(producto.precio),
        descuento_porcentaje=0.0,
        subtotal=float(producto.precio)
    )
    
    db.add(new_detalle)
    db.commit()
    
    print(f'✅ Venta de prueba creada: {new_venta.id[:8]}')
    print(f'✅ Total: ${new_venta.total:.2f}')
    
    db.close()
    
    # Probar generación de factura
    from pos_system.services.invoice_generator import invoice_generator
    invoice_path = invoice_generator.generate_invoice(str(new_venta.id))
    print(f'✅ Factura generada: {invoice_path}')
    
    import os
    if os.path.exists(invoice_path):
        size = os.path.getsize(invoice_path)
        print(f'✅ Archivo PDF creado ({size} bytes)')
    else:
        print('❌ Archivo PDF no creado')
    
except Exception as e:
    print(f'❌ Error: {str(e)}')
    import traceback
    traceback.print_exc()